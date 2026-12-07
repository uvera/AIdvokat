"""Reference-query evaluation: does retrieval surface documents on the right topic?

A document counts as relevant when its folded text contains every stem in
`relevant_all` (a cheap, transparent proxy for human relevance labels).
"""

from __future__ import annotations

import json
import sqlite3
from pathlib import Path

from .normalize import fold
from .search import search

DEFAULT_FILE = Path(__file__).resolve().parents[2] / "evals" / "reference_queries.json"


def load(path: Path = DEFAULT_FILE) -> list[dict]:
    return json.loads(path.read_text(encoding="utf-8"))


def relevant_ids(conn: sqlite3.Connection, stems: list[str]) -> set[int]:
    """Documents containing every stem (anywhere in the document, via FTS)."""
    sets = []
    for s in stems:
        rows = conn.execute(
            """SELECT DISTINCT c.document_id FROM chunks_fts f JOIN chunks c ON c.id=f.rowid
               JOIN documents d ON d.id=c.document_id
               WHERE chunks_fts MATCH ? AND d.status='ok'""", (f"{fold(s)}*",))
        sets.append({r[0] for r in rows})
    return set.intersection(*sets) if sets else set()


def run(conn: sqlite3.Connection, queries: list[dict], k: int = 10,
        modes: tuple[str, ...] = ("hybrid", "keyword", "semantic")) -> list[dict]:
    report = []
    for q in queries:
        rel = relevant_ids(conn, q["relevant_all"])
        row = {"id": q["id"], "query": q["query"], "relevant_in_db": len(rel)}
        for mode in modes:
            res = search(conn, q["query"], k, mode=mode, **q.get("filters", {}))
            hits = [r for r in res if r["id"] in rel]
            denom = min(k, len(rel))
            row[mode] = {
                "returned": len(res),
                "p@k": round(len(hits) / len(res), 2) if res else 0.0,
                "recall@k": round(len(hits) / denom, 2) if denom else None,
                "first_hit_rank": next((i + 1 for i, r in enumerate(res) if r["id"] in rel), None),
                "top": [r["case_no"] or r["title"] for r in res[:3]],
            }
        report.append(row)
    return report
