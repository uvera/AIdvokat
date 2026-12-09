"""Reference-query evaluation: does retrieval surface documents on the right topic?

A document counts as relevant when its folded text contains every stem in
`relevant_all` (a cheap, transparent proxy for human relevance labels).
"""

from __future__ import annotations

import json
import sqlite3
import time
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
        modes: tuple[str, ...] = ("hybrid", "keyword", "semantic"),
        repeats: int = 3) -> list[dict]:
    """Score and time each query in each mode.

    `repeats` searches per query/mode; the fastest is reported, so a cold page
    cache or a one-off model load does not masquerade as steady-state latency.
    """
    report = []
    for q in queries:
        rel = relevant_ids(conn, q["relevant_all"])
        row = {"id": q["id"], "query": q["query"], "relevant_in_db": len(rel)}
        for mode in modes:
            times = []
            res: list[dict] = []
            for _ in range(max(1, repeats)):
                t0 = time.perf_counter()
                res = search(conn, q["query"], k, mode=mode, **q.get("filters", {}))
                times.append((time.perf_counter() - t0) * 1000)
            hits = [r for r in res if r["id"] in rel]
            denom = min(k, len(rel))
            row[mode] = {
                "returned": len(res),
                "p@k": round(len(hits) / len(res), 2) if res else 0.0,
                "recall@k": round(len(hits) / denom, 2) if denom else None,
                "first_hit_rank": next((i + 1 for i, r in enumerate(res) if r["id"] in rel), None),
                "ms": round(min(times), 1),
                "top": [r["case_no"] or r["title"] for r in res[:3]],
            }
        report.append(row)
    return report


def _pct(xs: list[float], p: float) -> float:
    """Nearest-rank percentile; the reference sets are far too small for interpolation."""
    if not xs:
        return 0.0
    s = sorted(xs)
    return s[min(len(s) - 1, int(round(p / 100 * len(s) + 0.5)) - 1)]


def summarize(report: list[dict],
              modes: tuple[str, ...] = ("hybrid", "keyword", "semantic")) -> dict:
    """Per-mode aggregate quality and latency across all reference queries."""
    out = {}
    for mode in modes:
        rows = [r[mode] for r in report if mode in r]
        if not rows:
            continue
        ms = [r["ms"] for r in rows]
        recalls = [r["recall@k"] for r in rows if r["recall@k"] is not None]
        out[mode] = {
            "queries": len(rows),
            "p@k": round(sum(r["p@k"] for r in rows) / len(rows), 3),
            "recall@k": round(sum(recalls) / len(recalls), 3) if recalls else None,
            "ms_p50": round(_pct(ms, 50), 1),
            "ms_p95": round(_pct(ms, 95), 1),
            "ms_max": round(max(ms), 1),
        }
    return out
