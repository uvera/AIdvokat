"""SQLite storage: documents (also the fetch queue), chunks, FTS, vectors, state."""

from __future__ import annotations

import sqlite3
from datetime import datetime, timezone
from pathlib import Path

from . import config
from .normalize import fold

SCHEMA = """
CREATE TABLE IF NOT EXISTS documents (
  id INTEGER PRIMARY KEY,
  url TEXT UNIQUE NOT NULL,
  kind TEXT NOT NULL,            -- decision|bulletin|legal_position|sentence|harmonization|referat|comparative
  nid INTEGER,
  title TEXT,
  court TEXT,                    -- sc|vks|vs (decisions)
  matter TEXT,
  registrant TEXT,
  case_no TEXT,                  -- e.g. 'Рев2 3992/2023'
  case_key TEXT,                 -- fold(case_no) for lookups
  descriptors TEXT,
  decision_date TEXT,            -- ISO
  section_path TEXT,
  text TEXT,
  content_hash TEXT,
  pdf_path TEXT,
  source_etag TEXT,              -- PDFs: content-length/last-modified fingerprint
  status TEXT NOT NULL DEFAULT 'pending',   -- pending|ok|error|removed
  attempts INTEGER NOT NULL DEFAULT 0,
  last_error TEXT,
  first_seen_at TEXT,
  last_listed_at TEXT,
  fetched_at TEXT,
  updated_at TEXT,
  removed_at TEXT,
  indexed_hash TEXT              -- content_hash at last chunking
);
CREATE INDEX IF NOT EXISTS ix_doc_status ON documents(status, kind);
CREATE INDEX IF NOT EXISTS ix_doc_court_date ON documents(court, decision_date);
CREATE INDEX IF NOT EXISTS ix_doc_case ON documents(case_key);
CREATE INDEX IF NOT EXISTS ix_doc_nid ON documents(nid);

CREATE TABLE IF NOT EXISTS chunks (
  id INTEGER PRIMARY KEY,
  document_id INTEGER NOT NULL REFERENCES documents(id) ON DELETE CASCADE,
  ord INTEGER NOT NULL,
  text TEXT NOT NULL,
  embedded INTEGER NOT NULL DEFAULT 0
);
CREATE INDEX IF NOT EXISTS ix_chunk_doc ON chunks(document_id);
CREATE INDEX IF NOT EXISTS ix_chunk_emb ON chunks(embedded);

CREATE VIRTUAL TABLE IF NOT EXISTS chunks_fts USING fts5(body, tokenize='unicode61');

-- Consolidated law texts from pravno-informacioni-sistem.rs (see laws.py)
CREATE TABLE IF NOT EXISTS laws (
  code TEXT PRIMARY KEY,         -- ZPP, ZOO, ZKP...
  title TEXT NOT NULL,           -- base title
  full_title TEXT,               -- title with all Službeni glasnik amendments
  reg_id TEXT, uuid TEXT, url TEXT,
  content_hash TEXT, fetched_at TEXT, checked_at TEXT
);
CREATE TABLE IF NOT EXISTS law_articles (
  id INTEGER PRIMARY KEY,
  law_code TEXT NOT NULL REFERENCES laws(code) ON DELETE CASCADE,
  num TEXT NOT NULL,             -- '192', '425а'
  ord INTEGER NOT NULL,
  heading TEXT, section TEXT,
  text TEXT NOT NULL,
  UNIQUE(law_code, num)
);
CREATE VIRTUAL TABLE IF NOT EXISTS law_articles_fts USING fts5(body, tokenize='unicode61');

CREATE TABLE IF NOT EXISTS state (key TEXT PRIMARY KEY, value TEXT);

CREATE TABLE IF NOT EXISTS runs (
  id INTEGER PRIMARY KEY,
  mode TEXT, started_at TEXT, finished_at TEXT,
  listed INTEGER, new_docs INTEGER, fetched INTEGER, updated INTEGER,
  removed INTEGER, errors INTEGER, note TEXT
);
"""


def now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


class Conn(sqlite3.Connection):
    vec_ok: bool = False  # sqlite-vec extension loaded


def connect(path: Path | None = None, *, vec: bool = True) -> Conn:
    path = path or config.DB_PATH
    path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(path, timeout=60, factory=Conn)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA journal_mode=WAL")
    conn.execute("PRAGMA foreign_keys=ON")
    conn.execute("PRAGMA synchronous=NORMAL")
    conn.create_function("fold", 1, fold, deterministic=True)
    conn.executescript(SCHEMA)
    if vec:
        try:
            import sqlite_vec

            conn.enable_load_extension(True)
            sqlite_vec.load(conn)
            conn.enable_load_extension(False)
            conn.vec_ok = True
        except Exception:
            conn.vec_ok = False
    return conn


def get_state(conn: sqlite3.Connection, key: str, default: str | None = None) -> str | None:
    row = conn.execute("SELECT value FROM state WHERE key=?", (key,)).fetchone()
    return row[0] if row else default


def set_state(conn: sqlite3.Connection, key: str, value: str) -> None:
    conn.execute(
        "INSERT INTO state(key,value) VALUES(?,?) ON CONFLICT(key) DO UPDATE SET value=excluded.value",
        (key, value),
    )


def vec_table_exists(conn: sqlite3.Connection) -> bool:
    return bool(
        conn.execute("SELECT 1 FROM sqlite_master WHERE name='chunks_vec'").fetchone()
    )
