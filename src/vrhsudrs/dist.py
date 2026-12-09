"""Build the read-only database copy that ships to end users.

The working database is 4.33 GiB, and most of that is redundant for querying.
Measured with dbstat on 141k documents / 492k chunks:

    chunks.text                  1531 MB   zlib -> ~570 MB
    documents.text               1155 MB   zlib -> ~267 MB
    chunks_vec (float32)          722 MB   replaced by data/vectors.i8 (189 MB)
    chunks_fts_content            719 MB   a second copy of the folded chunk text
    chunks_fts_data               246 MB   the actual inverted index, kept
    indexes, laws, everything else ~58 MB

So the shipped copy drops the FTS content table (FTS5 `content=''` still
supports MATCH, bm25 and phrase queries), drops the vector table, compresses the
two text columns, and discards documents that are not `status='ok'` — which have
no text and cannot be searched. Target: about 1.1 GiB.

The working database is never modified; everything happens in the copy.
"""

from __future__ import annotations

import logging
import shutil
import sqlite3
from pathlib import Path

from . import config
from .db import compress_text
from .normalize import fold

log = logging.getLogger(__name__)

BATCH = 2_000


def _size(p: Path) -> str:
    return f"{p.stat().st_size / 2**30:.2f} GiB"


def _contentless_fts(conn: sqlite3.Connection) -> None:
    """Rebuild chunks_fts without its stored copy of the text."""
    conn.executescript("""
        CREATE VIRTUAL TABLE chunks_fts_new USING fts5(body, tokenize='unicode61', content='');
    """)
    n = conn.execute("SELECT count(*) FROM chunks").fetchone()[0]
    done = 0
    last = 0
    while True:
        rows = conn.execute(
            "SELECT id, text FROM chunks WHERE id>? ORDER BY id LIMIT ?",
            (last, BATCH)).fetchall()
        if not rows:
            break
        conn.executemany("INSERT INTO chunks_fts_new(rowid, body) VALUES(?,?)",
                         [(r["id"], fold(r["text"])) for r in rows])
        last = rows[-1]["id"]
        done += len(rows)
        if done % (BATCH * 25) == 0:
            conn.commit()
            log.info("fts %d/%d", done, n)
    conn.commit()
    conn.execute("DROP TABLE chunks_fts")
    conn.execute("ALTER TABLE chunks_fts_new RENAME TO chunks_fts")
    conn.commit()


def _compress(conn: sqlite3.Connection, table: str) -> None:
    """Move `text` into a zlib `textz` blob."""
    cols = {r[1] for r in conn.execute(f"PRAGMA table_info({table})")}
    if "textz" not in cols:
        conn.execute(f"ALTER TABLE {table} ADD COLUMN textz BLOB")
    n = conn.execute(f"SELECT count(*) FROM {table}").fetchone()[0]
    done = 0
    last = 0
    while True:
        # Walk by primary key. Selecting "the next rows that still have text"
        # re-scanned the already-converted prefix every batch, which on 492k
        # chunks is quadratic and was the dominant cost of this whole command.
        rows = conn.execute(
            f"SELECT id, text FROM {table} WHERE id>? ORDER BY id LIMIT ?",
            (last, BATCH)).fetchall()
        if not rows:
            break
        # chunks.text is NOT NULL, so the original is blanked rather than
        # nulled; db.row_text() treats empty and NULL alike.
        conn.executemany(
            f"UPDATE {table} SET textz=?, text='' WHERE id=?",
            [(compress_text(r["text"]), r["id"]) for r in rows if r["text"]])
        last = rows[-1]["id"]
        done += len(rows)
        if done % (BATCH * 25) == 0:
            conn.commit()
            log.info("%s %d/%d compressed", table, done, n)
    conn.commit()


def build(src: Path | None = None, dst: Path | None = None,
          *, compress: bool = True) -> Path:
    src = src or config.DB_PATH
    dst = dst or src.with_name("vrhsudrs-dist.db")
    if dst.exists():
        dst.unlink()
    for suffix in ("-wal", "-shm"):
        Path(str(dst) + suffix).unlink(missing_ok=True)

    log.info("copying %s (%s) -> %s", src, _size(src), dst)
    # Checkpoint first so the copy is self-contained without the WAL.
    with sqlite3.connect(src) as c:
        c.execute("PRAGMA wal_checkpoint(TRUNCATE)")
    shutil.copyfile(src, dst)

    conn = sqlite3.connect(dst, timeout=120)
    conn.row_factory = sqlite3.Row
    # This copy is a disposable build artifact: if the build dies you rerun it,
    # so there is nothing to crash-protect, and a journal plus an fsync per
    # batch over a 4.8 GB file is pure cost here.
    conn.execute("PRAGMA journal_mode=OFF")
    conn.execute("PRAGMA synchronous=OFF")
    conn.execute("PRAGMA cache_size=-524288")    # 512 MB
    conn.execute("PRAGMA temp_store=MEMORY")
    conn.create_function("fold", 1, fold, deterministic=True)

    # This file goes to end users, so verify it rather than discover a bad copy
    # later. A truncated or concurrently-written copy fails here, loudly.
    check = conn.execute("PRAGMA quick_check(1)").fetchone()[0]
    if check != "ok":
        raise RuntimeError(f"copy of {src} is not sound: {check}")

    try:
        import sqlite_vec

        conn.enable_load_extension(True)
        sqlite_vec.load(conn)
        conn.enable_load_extension(False)
    except Exception as e:  # noqa: BLE001
        log.warning("sqlite-vec not loadable (%s); chunks_vec cannot be dropped", e)

    gone = conn.execute("DELETE FROM documents WHERE status!='ok'").rowcount
    conn.commit()
    log.info("dropped %d non-ok documents", gone)

    log.info("rebuilding chunks_fts as contentless")
    _contentless_fts(conn)

    if conn.execute(
            "SELECT 1 FROM sqlite_master WHERE name='chunks_vec'").fetchone():
        log.info("dropping chunks_vec (data/vectors.i8 replaces it)")
        conn.execute("DROP TABLE chunks_vec")
        conn.commit()

    # embedded/attempts/last_error and the fetch-queue indexes are useless to a
    # read-only client and the indexes cost tens of MB.
    for ix in ("ix_chunk_emb", "ix_doc_status", "ix_doc_nid"):
        conn.execute(f"DROP INDEX IF EXISTS {ix}")
    conn.commit()

    if compress:
        for table in ("chunks", "documents"):
            log.info("compressing %s.text", table)
            _compress(conn, table)

    log.info("ANALYZE + VACUUM (several minutes)")
    conn.execute("ANALYZE")
    conn.commit()
    # Back to a journalled, single-file database for the shipped copy.
    conn.execute("PRAGMA journal_mode=DELETE")
    conn.execute("VACUUM")

    check = conn.execute("PRAGMA quick_check(1)").fetchone()[0]
    docs, chunks = conn.execute(
        "SELECT (SELECT count(*) FROM documents), (SELECT count(*) FROM chunks)").fetchone()
    conn.close()
    if check != "ok":
        raise RuntimeError(f"{dst} is not sound after transform: {check}")
    if not docs or not chunks:
        raise RuntimeError(f"{dst} came out empty: {docs} documents, {chunks} chunks")

    log.info("done: %s (%s, was %s) — %d documents, %d chunks",
             dst, _size(dst), _size(src), docs, chunks)
    return dst
