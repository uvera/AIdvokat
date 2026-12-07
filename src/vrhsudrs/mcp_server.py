"""MCP server exposing the case-law database to any MCP client
(Claude Code / Desktop, Cursor, ChatGPT connectors)."""

from __future__ import annotations

import sqlite3
from typing import Literal

from mcp.server.fastmcp import FastMCP

from . import db, search as S
from .listing import COURTS, MATTERS

INSTRUCTIONS = """\
База судске праксе Врховног суда Србије (vrh.sud.rs): одлуке Врховног суда (sc),
Врховног касационог суда (vks) и Врховног суда Србије (vs), билтени, правна схватања,
изабране сентенце и материјали о уједначавању праксе.
- Претрага ради и на латиници и на ћирилици, без обзира на дијакритике.
- Увек цитирај број предмета, суд, датум и URL извора из резултата.
- За пун текст одлуке позови get_document са id из резултата претраге."""

mcp = FastMCP("vrhsudrs", instructions=INSTRUCTIONS)

_conn: sqlite3.Connection | None = None


def conn() -> sqlite3.Connection:
    global _conn
    if _conn is None:
        _conn = db.connect()
    return _conn


Kind = Literal["decision", "bulletin", "legal_position", "sentence", "harmonization",
               "referat", "comparative"]


@mcp.tool()
def search_case_law(
    query: str,
    court: Literal["sc", "vks", "vs"] | None = None,
    matter: str | None = None,
    registrant: str | None = None,
    kind: Kind | None = None,
    date_from: str | None = None,
    date_to: str | None = None,
    k: int = 10,
    mode: Literal["hybrid", "keyword", "semantic"] = "hybrid",
) -> list[dict]:
    """Search Serbian Supreme Court case law.

    Args:
        query: natural-language or keyword query, Latin or Cyrillic
            (e.g. "otkaz ugovora o radu zbog tehnološkog viška").
        court: sc = Врховни суд (2024–), vks = Врховни касациони суд (2010–2023),
            vs = Врховни суд Србије (–2009).
        matter: Грађанска / Кривична / Управна / "Заштита права на суђење у разумном року"
            (Latin OK: "gradjanska", "krivicna").
        registrant: case register, e.g. "Рев", "Рев2", "Прев", "Кзз", "Уж" (Latin OK).
        kind: limit to a document type; decisions are the bulk.
        date_from / date_to: ISO dates (YYYY-MM-DD) on the decision date.
        k: number of documents to return (max 50).
        mode: hybrid (default), keyword (BM25 only), semantic (vectors only).
    """
    return S.search(conn(), query, min(max(k, 1), 50), court=court, matter=matter,
                    registrant=registrant, kind=kind, date_from=date_from, date_to=date_to,
                    mode=mode)


@mcp.tool()
def get_document(id: int | None = None, case_no: str | None = None,
                 max_chars: int = 60000) -> dict:
    """Full text and metadata of one document.

    Args:
        id: document id from search_case_law results (preferred).
        case_no: case number such as "Рев2 3992/2023" or "Rev2 3992/2023".
        max_chars: truncate very long texts (bulletins can be hundreds of pages).
    """
    d = S.get_document(conn(), id=id, case_no=case_no)
    if d is None:
        return {"error": "not found"}
    text = d["text"] or ""
    return {
        "id": d["id"], "kind": d["kind"], "title": d["title"], "case_no": d["case_no"],
        "court": COURTS.get(d["court"] or ""), "matter": d["matter"],
        "registrant": d["registrant"], "decision_date": d["decision_date"],
        "descriptors": d["descriptors"], "section": d["section_path"], "url": d["url"],
        "status": d["status"], "chars": len(text),
        "truncated": len(text) > max_chars, "text": text[:max_chars],
    }


@mcp.tool()
def list_filters() -> dict:
    """Allowed filter values and the registrants actually present in the database."""
    regs = [r[0] for r in conn().execute(
        """SELECT registrant FROM documents WHERE registrant IS NOT NULL
           GROUP BY registrant ORDER BY count(*) DESC""")]
    return {"courts": COURTS, "matters": list(MATTERS.values()), "registrants": regs,
            "kinds": list(Kind.__args__)}


@mcp.tool()
def get_stats() -> dict:
    """Database coverage: counts per kind/court, newest decision dates, last sync time."""
    c = conn()
    by_kind = {r[0]: r[1] for r in c.execute(
        "SELECT kind, count(*) FROM documents WHERE status='ok' GROUP BY kind")}
    by_court = {r[0]: {"count": r[1], "newest": r[2], "oldest": r[3]} for r in c.execute(
        """SELECT court, count(*), max(decision_date), min(decision_date) FROM documents
           WHERE kind='decision' AND status='ok' GROUP BY court""")}
    last = c.execute("SELECT mode, finished_at FROM runs ORDER BY id DESC LIMIT 1").fetchone()
    pending = c.execute("SELECT count(*) FROM documents WHERE status='pending'").fetchone()[0]
    return {"documents_by_kind": by_kind, "decisions_by_court": by_court,
            "pending_fetch": pending,
            "last_run": dict(last) if last else None,
            "embed_model": db.get_state(c, "embed_model")}


def run(http: str | None = None) -> None:
    if http:
        host, _, port = http.rpartition(":")
        mcp.settings.host = host or "127.0.0.1"
        mcp.settings.port = int(port)
        mcp.run(transport="streamable-http")
    else:
        mcp.run()
