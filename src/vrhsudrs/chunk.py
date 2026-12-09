"""Split documents into retrieval chunks and maintain the FTS index."""

from __future__ import annotations

import logging
import re
import sqlite3

from . import config
from .listing import COURTS
from .normalize import fold

log = logging.getLogger(__name__)

KIND_LABEL = {
    "decision": "Одлука",
    "bulletin": "Билтен",
    "legal_position": "Правно схватање",
    "sentence": "Сентенца",
    "harmonization": "Уједначавање праксе",
    "referat": "Реферат",
    "comparative": "Упоредна пракса",
}

_SENT = re.compile(r"(?<=[.!?;:])\s+")


def _split_long(par: str, max_chars: int) -> list[str]:
    out, cur = [], ""
    for s in _SENT.split(par):
        if len(cur) + len(s) + 1 > max_chars and cur:
            out.append(cur)
            cur = ""
        while len(s) > max_chars:  # pathological: no sentence breaks
            out.append(s[:max_chars])
            s = s[max_chars:]
        cur = f"{cur} {s}".strip()
    if cur:
        out.append(cur)
    return out


def chunk_text(text: str, max_chars: int = config.CHUNK_CHARS,
               overlap: int = config.CHUNK_OVERLAP) -> list[str]:
    pars: list[str] = []
    for p in (p.strip() for p in text.split("\n\n")):
        if p:
            pars.extend(_split_long(p, max_chars) if len(p) > max_chars else [p])
    chunks: list[str] = []
    cur: list[str] = []
    size = 0
    for p in pars:
        if size + len(p) > max_chars and cur:
            chunks.append("\n\n".join(cur))
            # carry trailing paragraphs up to `overlap` chars as context
            tail: list[str] = []
            t = 0
            for q in reversed(cur):
                if t + len(q) > overlap:
                    break
                tail.insert(0, q)
                t += len(q)
            cur, size = tail, t
        cur.append(p)
        size += len(p)
    if cur:
        chunks.append("\n\n".join(cur))
    return chunks


def header(doc: sqlite3.Row) -> str:
    parts = [KIND_LABEL.get(doc["kind"], doc["kind"])]
    if doc["court"]:
        parts.append(COURTS.get(doc["court"], doc["court"]))
    if doc["case_no"]:
        parts.append(doc["case_no"])
    elif doc["title"]:
        parts.append(doc["title"])
    if doc["decision_date"]:
        parts.append(doc["decision_date"])
    if doc["matter"]:
        parts.append(f"{doc['matter']} материја")
    if doc["section_path"]:
        parts.append(doc["section_path"])
    return " | ".join(parts)


def delete_chunks(conn: sqlite3.Connection, doc_id: int, vec: bool) -> None:
    ids = [r[0] for r in conn.execute("SELECT id FROM chunks WHERE document_id=?", (doc_id,))]
    if not ids:
        return
    qs = ",".join("?" * len(ids))
    conn.execute(f"DELETE FROM chunks_fts WHERE rowid IN ({qs})", ids)
    if vec:
        conn.execute(f"DELETE FROM chunks_vec WHERE rowid IN ({qs})", ids)
    conn.execute("DELETE FROM chunks WHERE document_id=?", (doc_id,))


def index_pending(conn: sqlite3.Connection, limit: int | None = None) -> int:
    """(Re)chunk documents whose text changed since last indexing; drop removed ones."""
    from .db import vec_table_exists

    # The shipped copy (`vrhsudrs build-dist`) has a contentless FTS index and
    # no vector table, so it cannot be incrementally reindexed: say so instead
    # of failing later inside an FTS delete.
    fts_sql = conn.execute(
        "SELECT sql FROM sqlite_master WHERE name='chunks_fts'").fetchone()
    if fts_sql and "content=''" in (fts_sql[0] or ""):
        raise RuntimeError(
            "this is a distribution database (build-dist): it is a read-only "
            "snapshot and cannot be reindexed. Sync against the working "
            "database and build a new distribution copy.")

    vec = getattr(conn, "vec_ok", False) and vec_table_exists(conn)

    # Every chunk must belong to a status='ok' document: search.py relies on that
    # invariant to drop the documents join from the keyword hot path. Drop chunks
    # of anything that left 'ok', not just 'removed'.
    for (doc_id,) in conn.execute(
            "SELECT id FROM documents WHERE status!='ok' AND indexed_hash IS NOT NULL").fetchall():
        delete_chunks(conn, doc_id, vec)
        conn.execute("UPDATE documents SET indexed_hash=NULL WHERE id=?", (doc_id,))
    conn.commit()

    sql = """SELECT * FROM documents WHERE status='ok' AND text IS NOT NULL AND length(text)>0
             AND (indexed_hash IS NULL OR indexed_hash != content_hash)"""
    if limit:
        sql += f" LIMIT {int(limit)}"
    rows = conn.execute(sql).fetchall()
    for i, doc in enumerate(rows, 1):
        delete_chunks(conn, doc["id"], vec)
        head = header(doc)
        for ord_, body in enumerate(chunk_text(doc["text"])):
            text = f"{head}\n\n{body}"
            cid = conn.execute(
                "INSERT INTO chunks(document_id, ord, text) VALUES(?,?,?)",
                (doc["id"], ord_, text)).lastrowid
            conn.execute("INSERT INTO chunks_fts(rowid, body) VALUES(?,?)", (cid, fold(text)))
        conn.execute("UPDATE documents SET indexed_hash=content_hash WHERE id=?", (doc["id"],))
        if i % 500 == 0:
            conn.commit()
            log.info("indexed %d/%d", i, len(rows))
    conn.commit()
    return len(rows)
