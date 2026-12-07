"""Optional dense embeddings (pip install -e '.[embed]')."""

from __future__ import annotations

import logging
import sqlite3
from functools import lru_cache

from . import config
from .db import get_state, set_state, vec_table_exists

log = logging.getLogger(__name__)


def available() -> bool:
    try:
        import sentence_transformers  # noqa: F401
    except ImportError:
        return False
    return True


@lru_cache(maxsize=2)
def _model(name: str):
    from sentence_transformers import SentenceTransformer

    return SentenceTransformer(name, device="cpu")


def _prefixes(name: str) -> tuple[str, str]:
    """(query_prefix, passage_prefix) required by some model families."""
    n = name.lower()
    if "e5" in n:
        return "query: ", "passage: "
    return "", ""


def encode(texts: list[str], name: str, *, query: bool) -> list[list[float]]:
    qp, pp = _prefixes(name)
    pre = qp if query else pp
    m = _model(name)
    return m.encode([pre + t for t in texts], normalize_embeddings=True,
                    batch_size=32, show_progress_bar=False).tolist()


def ensure_vec_table(conn: sqlite3.Connection, name: str) -> None:
    """Create chunks_vec for this model; rebuild if the model changed."""
    dim = _model(name).get_sentence_embedding_dimension()
    current = get_state(conn, "embed_model")
    if vec_table_exists(conn) and current == name:
        return
    if vec_table_exists(conn):
        log.warning("embedding model changed %s -> %s; rebuilding vectors", current, name)
        conn.execute("DROP TABLE chunks_vec")
        conn.execute("UPDATE chunks SET embedded=0")
    conn.execute(f"CREATE VIRTUAL TABLE chunks_vec USING vec0(embedding float[{dim}] distance_metric=cosine)")
    set_state(conn, "embed_model", name)
    conn.commit()


def embed_pending(conn: sqlite3.Connection, name: str = config.EMBED_MODEL,
                  batch: int = 256, limit: int | None = None) -> int:
    import sqlite_vec

    if not getattr(conn, "vec_ok", False):
        raise RuntimeError("sqlite-vec extension not loadable")
    ensure_vec_table(conn, name)
    done = 0
    total = conn.execute("SELECT count(*) FROM chunks WHERE embedded=0").fetchone()[0]
    if limit:
        total = min(total, limit)
    while done < total:
        rows = conn.execute(
            "SELECT id, text FROM chunks WHERE embedded=0 ORDER BY id LIMIT ?",
            (min(batch, total - done),)).fetchall()
        if not rows:
            break
        vecs = encode([r["text"] for r in rows], name, query=False)
        for r, v in zip(rows, vecs):
            conn.execute("DELETE FROM chunks_vec WHERE rowid=?", (r["id"],))
            conn.execute("INSERT INTO chunks_vec(rowid, embedding) VALUES(?,?)",
                         (r["id"], sqlite_vec.serialize_float32(v)))
            conn.execute("UPDATE chunks SET embedded=1 WHERE id=?", (r["id"],))
        conn.commit()
        done += len(rows)
        log.info("embedded %d/%d", done, total)
    return done
