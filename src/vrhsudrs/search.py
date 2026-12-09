"""Hybrid retrieval: FTS5 BM25 (script/diacritic-folded) + optional vectors, fused with RRF."""

from __future__ import annotations

import logging
import re
import sqlite3

from .db import get_state, row_text, vec_table_exists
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
    # Function words that survive stemming into huge prefix terms: 'zbog' alone
    # matches 179k chunks and contributes nothing to ranking.
    "kod", "zbog", "radi", "usled", "prilikom", "bez", "te", "ni", "niti", "ako", "jer", "pa",
    "sto", "sta", "ovaj", "ova", "ovo", "kada", "kad", "gde", "kako", "nego", "sve", "svi",
    "nije", "bio", "bila", "bilo", "ima", "imao", "no", "pak", "pre", "posle",
}

# Shortest prefix a stemmed term may be cut down to. Below 4 characters prefixes
# stop being specific in Serbian: 'rad*' matches 240k chunks and 'sah*' (from
# 'šaht') matches sahrana/šahisti. Measured on the 492k-chunk index.
MIN_STEM = 4

_PHRASE_RE = re.compile(r'"([^"]*)"')


def _stem(t: str) -> str:
    """Prefix term for Serbian inflection, never cut below MIN_STEM characters."""
    if not t.isalpha() or len(t) < MIN_STEM:
        return t
    return t[: max(MIN_STEM, len(t) - 2)] + "*"


def query_terms(q: str) -> list[str]:
    terms = []
    for t in re.findall(r"[0-9a-z]+", fold(q)):
        if t in STOP or (len(t) < 2 and not t.isdigit()):
            continue
        terms.append(_stem(t))
    return list(dict.fromkeys(terms))


def parse_query(q: str) -> tuple[list[str], list[str]]:
    """Split a query into FTS5 phrases (from "quotes") and stemmed loose terms.

    Quoting is how a user asks whether a wording actually occurs — e.g.
    "revizioni šaht" must not degrade into revizio* OR saht*.
    """
    phrases = []

    def take(m: re.Match) -> str:
        words = re.findall(r"[0-9a-z]+", fold(m.group(1)))
        if words:
            phrases.append(" ".join(words))
        return " "

    rest = _PHRASE_RE.sub(take, q)
    return list(dict.fromkeys(phrases)), query_terms(rest)


def match_exprs(phrases: list[str], terms: list[str]) -> list[str]:
    """FTS5 operands, phrases first (a phrase is the stronger constraint)."""
    return [f'"{p}"' for p in phrases] + terms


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
    # No d.status='ok' here: index_pending() only ever chunks status='ok'
    # documents and drops the chunks of any other status, so the predicate is a
    # no-op that cost ~0.6 s per query by forcing a join over the whole match set.
    return " AND ".join(where), args


def _fts_match(conn, match: str, where: str, args: list, n: int) -> list[sqlite3.Row]:
    if where:
        # A document-level filter cannot be applied after LIMIT without losing
        # recall, so these queries still pay the join.
        return conn.execute(
            f"""SELECT c.id AS chunk_id, c.document_id FROM chunks_fts f
                JOIN chunks c ON c.id=f.rowid JOIN documents d ON d.id=c.document_id
                WHERE chunks_fts MATCH ? AND {where}
                ORDER BY bm25(chunks_fts) LIMIT ?""",
            [match, *args, n]).fetchall()
    # Unfiltered: rank and cut inside the FTS index, then join only the survivors
    # instead of every matching chunk.
    return conn.execute(
        """WITH hits AS (SELECT rowid AS rid FROM chunks_fts
                         WHERE chunks_fts MATCH ? ORDER BY rank LIMIT ?)
           SELECT c.id AS chunk_id, c.document_id FROM hits JOIN chunks c ON c.id=hits.rid""",
        [match, n]).fetchall()


def _fts(conn, phrases, terms, where, args, n) -> list[sqlite3.Row]:
    """Conjunctive first, then disjunctive for the tail.

    Requiring every term keeps the match set small (0.06 s vs 1.66 s on a 6-term
    query) and puts documents that satisfy the whole query ahead of those that
    merely share a common word. OR only fills the remaining slots.
    """
    exprs = match_exprs(phrases, terms)
    if not exprs:
        return []
    if len(exprs) == 1:
        return _fts_match(conn, exprs[0], where, args, n)
    rows = _fts_match(conn, " AND ".join(exprs), where, args, n)
    if len(rows) < n:
        seen = {r["chunk_id"] for r in rows}
        rows = rows + [r for r in _fts_match(conn, " OR ".join(exprs), where, args, n)
                       if r["chunk_id"] not in seen]
    return rows[:n]


def _vec_numpy(conn, qv, where, args, n) -> list[sqlite3.Row]:
    """KNN over the int8 sidecar, then resolve ids (and filters) in SQLite.

    Both lookups are driven by primary key on purpose. Letting SQLite see
    `c.id IN (<900 ids>) AND d.court=?` in one statement made it drive from
    ix_doc_court_date instead — 17.5k documents, their ~150k chunks, then the IN
    list as a filter: 4120 ms against 115 ms for the same work done as two
    rowid-keyed queries.
    """
    from . import vectors

    hits = vectors.index().topk(qv, n if not where else n * 3)
    if not hits:
        return []
    ids = [h[0] for h in hits]
    qs = ",".join("?" * len(ids))
    rows = conn.execute(
        f"SELECT c.id AS chunk_id, c.document_id FROM chunks c WHERE c.id IN ({qs})",
        ids).fetchall()

    if where:
        doc_ids = list({r["document_id"] for r in rows})
        dqs = ",".join("?" * len(doc_ids))
        keep = {r[0] for r in conn.execute(
            f"SELECT d.id FROM documents d WHERE d.id IN ({dqs}) AND {where}",
            [*doc_ids, *args])}
        rows = [r for r in rows if r["document_id"] in keep]

    # SQL gives no ordering guarantee; restore the distance order from topk.
    rank = {cid: i for i, cid in enumerate(ids)}
    rows.sort(key=lambda r: rank[r["chunk_id"]])
    return rows[:n]


def _vec(conn, query, where, args, n) -> list[sqlite3.Row]:
    model = get_state(conn, "embed_model")
    from . import embed, vectors

    if not model or not embed.available(model):
        return []
    qvec = embed.encode_query(query, model)

    if vectors.available(model):
        return _vec_numpy(conn, qvec, where, args, n)

    # Fallback: brute-force scan inside SQLite (~30x slower; used until
    # `vrhsudrs build-vectors` has run).
    if not (getattr(conn, "vec_ok", False) and vec_table_exists(conn)):
        return []
    import sqlite_vec

    qv = sqlite_vec.serialize_float32(qvec)
    if not where:
        return conn.execute(
            """WITH knn AS (SELECT rowid, distance FROM chunks_vec
                            WHERE embedding MATCH ? AND k=?)
               SELECT c.id AS chunk_id, c.document_id FROM knn
               JOIN chunks c ON c.id=knn.rowid ORDER BY knn.distance""",
            [qv, n]).fetchall()
    return conn.execute(
        f"""WITH knn AS (SELECT rowid, distance FROM chunks_vec WHERE embedding MATCH ? AND k=?)
            SELECT c.id AS chunk_id, c.document_id FROM knn
            JOIN chunks c ON c.id=knn.rowid JOIN documents d ON d.id=c.document_id
            WHERE {where} ORDER BY knn.distance""",
        [qv, n * 3, *args]).fetchall()[:n]


def snippet(text: str, terms: list[str], size: int = 700) -> str:
    body = text.split("\n\n", 1)[1] if "\n\n" in text else text
    pars = [p for p in body.split("\n\n") if p.strip()]
    stems = [t.rstrip("*").strip('"') for t in terms if t.strip('"')]
    best = max(pars, key=lambda p: sum(fold(p).count(s) for s in stems), default=body)
    return best if len(best) <= size else best[:size].rsplit(" ", 1)[0] + " …"


def search(conn: sqlite3.Connection, query: str, k: int = 10, *, court: str | None = None,
           matter: str | None = None, registrant: str | None = None, kind: str | None = None,
           date_from: str | None = None, date_to: str | None = None,
           mode: str = "hybrid") -> list[dict]:
    where, args = _filters(court, matter, registrant, kind, date_from, date_to)
    phrases, terms = parse_query(query)
    lists: list[tuple[float, list]] = []
    if mode in ("hybrid", "keyword"):
        lists.append((WEIGHTS["keyword"], _fts(conn, phrases, terms, where, args, CANDIDATES)))
    # A quoted phrase is a lexical question ("does this wording occur?"), so
    # padding it out to k with semantically-similar-but-different documents is
    # worse than returning the three documents that actually contain it.
    if phrases and mode == "hybrid":
        mode = "keyword"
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
        # Named columns, not SELECT *: documents.text averages 21 KB and is not
        # used here, so SELECT * pulled ~200 KB of blob per result page.
        d = conn.execute(
            """SELECT id, kind, title, case_no, court, matter, registrant,
                      decision_date, section_path, url FROM documents WHERE id=?""",
            (doc_id,)).fetchone()
        ch = conn.execute("SELECT * FROM chunks WHERE id=?", (best_chunk[doc_id],)).fetchone()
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
            "snippet": snippet(row_text(ch), match_exprs(phrases, terms)) if ch else "",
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
