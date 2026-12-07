"""Hybrid retrieval: FTS5 BM25 (script/diacritic-folded) + optional vectors, fused with RRF."""

from __future__ import annotations

import logging
import re
import sqlite3

from .db import get_state, vec_table_exists
from .listing import COURTS
from .normalize import fold

log = logging.getLogger(__name__)

RRF_K = 60
CANDIDATES = 300
# Fusion weights. e5-small is weak on Serbian legal vocabulary, so BM25 leads and
# vectors mainly rescue paraphrased queries. Tuned on evals/reference_queries.json.
WEIGHTS = {"keyword": 1.0, "semantic": 0.15}

STOP = {
    "i", "u", "o", "na", "za", "od", "do", "se", "je", "da", "li", "sa", "s", "k", "ka", "po",
    "pri", "iz", "ili", "a", "ali", "kao", "to", "taj", "koji", "koja", "koje", "su", "biti",
    "the", "and", "of",
}


def query_terms(q: str) -> list[str]:
    toks = re.findall(r"[0-9a-z]+", fold(q))
    terms = []
    for t in toks:
        if t in STOP or (len(t) < 2 and not t.isdigit()):
            continue
        if t.isalpha() and len(t) >= 4:  # crude prefix stemming for Serbian inflection
            t = t[: len(t) - (2 if len(t) >= 7 else 1)] + "*"
        terms.append(t)
    return list(dict.fromkeys(terms))


def _filters(court, matter, registrant, kind, date_from, date_to) -> tuple[str, list]:
    where, args = [], []
    if court:
        c = court.strip().lower()
        if c not in COURTS:
            match = [k for k, v in COURTS.items() if fold(v) == fold(court)]
            c = match[0] if match else c
        where.append("d.court=?")
        args.append(c)
    if matter:
        where.append("fold(d.matter) LIKE ?")
        args.append(fold(matter).split()[0] + "%")
    if registrant:
        where.append("fold(d.registrant)=?")
        args.append(fold(registrant))
    if kind:
        where.append("d.kind=?")
        args.append(kind)
    if date_from:
        where.append("d.decision_date>=?")
        args.append(date_from)
    if date_to:
        where.append("d.decision_date<=?")
        args.append(date_to)
    where.append("d.status='ok'")
    return " AND ".join(where), args


def _fts(conn, terms, where, args, n) -> list[sqlite3.Row]:
    if not terms:
        return []
    match = " OR ".join(terms)
    return conn.execute(
        f"""SELECT c.id AS chunk_id, c.document_id FROM chunks_fts f
            JOIN chunks c ON c.id=f.rowid JOIN documents d ON d.id=c.document_id
            WHERE chunks_fts MATCH ? AND {where}
            ORDER BY bm25(chunks_fts) LIMIT ?""",
        [match, *args, n]).fetchall()


def _vec(conn, query, where, args, n) -> list[sqlite3.Row]:
    if not (getattr(conn, "vec_ok", False) and vec_table_exists(conn)):
        return []
    model = get_state(conn, "embed_model")
    from . import embed

    if not model or not embed.available():
        return []
    import sqlite_vec

    qv = sqlite_vec.serialize_float32(embed.encode([query], model, query=True)[0])
    return conn.execute(
        f"""WITH knn AS (SELECT rowid, distance FROM chunks_vec WHERE embedding MATCH ? AND k=?)
            SELECT c.id AS chunk_id, c.document_id FROM knn
            JOIN chunks c ON c.id=knn.rowid JOIN documents d ON d.id=c.document_id
            WHERE {where} ORDER BY knn.distance""",
        [qv, n * 3, *args]).fetchall()[:n]


def snippet(text: str, terms: list[str], size: int = 700) -> str:
    body = text.split("\n\n", 1)[1] if "\n\n" in text else text
    pars = [p for p in body.split("\n\n") if p.strip()]
    stems = [t.rstrip("*") for t in terms]
    best = max(pars, key=lambda p: sum(fold(p).count(s) for s in stems), default=body)
    return best if len(best) <= size else best[:size].rsplit(" ", 1)[0] + " …"


def search(conn: sqlite3.Connection, query: str, k: int = 10, *, court: str | None = None,
           matter: str | None = None, registrant: str | None = None, kind: str | None = None,
           date_from: str | None = None, date_to: str | None = None,
           mode: str = "hybrid") -> list[dict]:
    where, args = _filters(court, matter, registrant, kind, date_from, date_to)
    terms = query_terms(query)
    lists: list[tuple[float, list]] = []
    if mode in ("hybrid", "keyword"):
        lists.append((WEIGHTS["keyword"], _fts(conn, terms, where, args, CANDIDATES)))
    if mode in ("hybrid", "semantic"):
        try:
            lists.append((WEIGHTS["semantic"], _vec(conn, query, where, args, CANDIDATES)))
        except Exception as e:  # noqa: BLE001 — fall back to keyword only
            log.warning("vector search failed: %s", e)

    scores: dict[int, float] = {}
    best_chunk: dict[int, int] = {}
    for weight, rows in lists:
        seen_docs: set[int] = set()
        rank = 0
        for r in rows:
            if r["document_id"] in seen_docs:
                continue
            seen_docs.add(r["document_id"])
            rank += 1
            scores[r["document_id"]] = scores.get(r["document_id"], 0) + weight / (RRF_K + rank)
            best_chunk.setdefault(r["document_id"], r["chunk_id"])

    top = sorted(scores, key=scores.get, reverse=True)[:k]
    out = []
    for doc_id in top:
        d = conn.execute("SELECT * FROM documents WHERE id=?", (doc_id,)).fetchone()
        ch = conn.execute("SELECT text FROM chunks WHERE id=?", (best_chunk[doc_id],)).fetchone()
        out.append({
            "id": d["id"],
            "kind": d["kind"],
            "title": d["title"],
            "case_no": d["case_no"],
            "court": COURTS.get(d["court"] or "", None),
            "matter": d["matter"],
            "registrant": d["registrant"],
            "decision_date": d["decision_date"],
            "section": d["section_path"],
            "url": d["url"],
            "score": round(scores[doc_id], 5),
            "snippet": snippet(ch["text"], terms) if ch else "",
        })
    return out


def get_document(conn: sqlite3.Connection, *, id: int | None = None, case_no: str | None = None,
                 url: str | None = None) -> sqlite3.Row | None:
    if id is not None:
        return conn.execute("SELECT * FROM documents WHERE id=?", (id,)).fetchone()
    if url:
        return conn.execute("SELECT * FROM documents WHERE url=?", (url,)).fetchone()
    if case_no:
        key = re.sub(r"\s+", " ", fold(case_no)).strip()
        return conn.execute(
            "SELECT * FROM documents WHERE case_key=? ORDER BY decision_date DESC LIMIT 1",
            (key,)).fetchone()
    return None
