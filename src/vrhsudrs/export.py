"""Export to plain files for tools without MCP (Cursor docs, ChatGPT projects, other vector DBs)."""

from __future__ import annotations

import json
import re
import sqlite3
from pathlib import Path

from .listing import COURTS
from .normalize import fold

META = ("id", "kind", "title", "case_no", "court", "matter", "registrant", "decision_date",
        "descriptors", "section_path", "url", "updated_at")


def _meta(d: sqlite3.Row) -> dict:
    m = {k: d[k] for k in META if d[k] not in (None, "")}
    if d["court"]:
        m["court_name"] = COURTS.get(d["court"])
    return m


def _slug(s: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", fold(s)).strip("-")[:100] or "doc"


def _yaml_val(v) -> str:
    return json.dumps(v, ensure_ascii=False)  # JSON strings are valid YAML scalars


def export_md(conn: sqlite3.Connection, out: Path, since: str | None = None) -> int:
    n = 0
    sql = "SELECT * FROM documents WHERE status='ok' AND length(text)>0"
    args: list = []
    if since:
        sql += " AND updated_at>=?"
        args.append(since)
    for d in conn.execute(sql, args):
        sub = out / d["kind"] / (d["court"] or "")
        sub.mkdir(parents=True, exist_ok=True)
        name = f"{d['id']}-{_slug(d['case_no'] or d['title'] or '')}.md"
        fm = "\n".join(f"{k}: {_yaml_val(v)}" for k, v in _meta(d).items())
        title = d["title"] or d["case_no"] or ""
        (sub / name).write_text(f"---\n{fm}\n---\n\n# {title}\n\n{d['text']}\n", encoding="utf-8")
        n += 1
    return n


def export_jsonl(conn: sqlite3.Connection, out: Path) -> int:
    """One line per chunk with document metadata — ready for any embedding pipeline."""
    out.parent.mkdir(parents=True, exist_ok=True)
    n = 0
    with out.open("w", encoding="utf-8") as f:
        for r in conn.execute(
                """SELECT c.id AS chunk_id, c.ord, c.text AS chunk, d.* FROM chunks c
                   JOIN documents d ON d.id=c.document_id WHERE d.status='ok'
                   ORDER BY d.id, c.ord"""):
            rec = {"chunk_id": r["chunk_id"], "ord": r["ord"], "text": r["chunk"], **_meta(r)}
            rec["document_id"] = rec.pop("id")
            f.write(json.dumps(rec, ensure_ascii=False) + "\n")
            n += 1
    return n
