"""Constitutional Court of Serbia (ustavni.sud.rs) case-law database.

Listing: /sudska-praksa/baza-sudske-prakse?...&limit=500&startfrom=N (plain GET, no captcha),
a table of decisions with metadata. Full text: pregled-dokumenta?PredmetId=N, inside
div.text-content.doc. Stored in `documents` as kind='decision', court='us', so chunking,
embeddings, search and MCP tools work unchanged.
"""

from __future__ import annotations

import logging
import re
import sqlite3
from collections.abc import Iterator
from urllib.parse import urlencode

from selectolax.lexbor import LexborHTMLParser

from .db import get_state, now
from .normalize import fold, html_to_text, parse_date

log = logging.getLogger(__name__)

BASE = "https://ustavni.sud.rs"
LIST_PATH = "/sudska-praksa/baza-sudske-prakse"
DOC_PATH = "/sudska-praksa/baza-sudske-prakse/pregled-dokumenta"
COURT = "us"
PAGE_SIZE = 500

_LABELS = {
    "Предмет": "case_no",
    "Датум доношења одлуке": "date",
    "Исход": "outcome",
    "Правна област": "matter",
    "Члан и став Устава": "articles",
    "Подносилац": "applicant",
    "Напомена": "note",
}


def listing_url(startfrom: int, limit: int = PAGE_SIZE) -> str:
    q = {"keywords": "", "HtmlType": 1, "PravnaOblastId": 0, "limit": limit,
         "startfrom": startfrom, "sortBy": "dateDESC", "action": 1}
    return f"{BASE}{LIST_PATH}?{urlencode(q)}"


def doc_url(predmet_id: int) -> str:
    return f"{BASE}{DOC_PATH}?PredmetId={predmet_id}"


def parse_total(html: str) -> int | None:
    m = re.search(r"Укупно пронађено\s+(\d+)", html)
    return int(m.group(1)) if m else None


def parse_listing(html: str) -> list[dict]:
    """Rows of the results table -> document dicts (metadata only)."""
    tree = LexborHTMLParser(html)
    out: list[dict] = []
    for a in tree.css("table.results a.primary"):
        m = re.search(r"PredmetId=(\d+)", a.attributes.get("href") or "")
        if not m:
            continue
        row = a.parent.parent
        details = row.next
        while details is not None and details.tag != "tr":
            details = details.next
        meta: dict[str, str] = {}
        if details is not None:
            for li in details.css("li"):
                lab = li.css_first("label")
                if not lab:
                    continue
                key = _LABELS.get(lab.text().strip().rstrip(":"))
                if key:
                    meta[key] = re.sub(r"\s+", " ", li.text().replace(lab.text(), "", 1)).strip()
        case_no = meta.get("case_no") or row.css_first("td").text().strip()
        pid = int(m.group(1))
        reg = re.match(r"^([^\s\-–]+)", case_no)
        desc = "; ".join(x for x in (meta.get("outcome"), meta.get("articles") and
                                     f"Устав: {meta['articles']}", meta.get("note")) if x)
        out.append({
            "url": doc_url(pid), "nid": pid, "title": case_no, "court": COURT,
            "matter": meta.get("matter"), "registrant": reg.group(1) if reg else None,
            "case_no": case_no, "descriptors": desc or None,
            "decision_date": parse_date(meta.get("date")),
        })
    return out


def parse_document(html: str) -> str:
    node = LexborHTMLParser(html).css_first("div.text-content.doc")
    return html_to_text(node.html) if node else ""


def iter_listing(client, full: bool, known: set[str]) -> Iterator[dict]:
    """Newest first. Incremental mode stops after a page with no unseen decisions."""
    start, total = 0, None
    while True:
        r = client.get(listing_url(start))
        r.raise_for_status()
        if total is None:
            total = parse_total(r.text)
            log.info("ustavni: %s decisions listed on site", total)
        items = parse_listing(r.text)
        if not items:
            return
        yield from items
        if not full and all(it["url"] in known for it in items):
            return
        start += PAGE_SIZE
        if total is not None and start >= total:
            return


def upsert(conn: sqlite3.Connection, it: dict, ts: str) -> bool:
    new = conn.execute("SELECT 1 FROM documents WHERE url=?", (it["url"],)).fetchone() is None
    conn.execute(
        """INSERT INTO documents(url, kind, nid, title, court, matter, registrant, case_no,
                                 case_key, descriptors, decision_date, status, first_seen_at,
                                 last_listed_at)
           VALUES(:url,'decision',:nid,:title,:court,:matter,:registrant,:case_no,:case_key,
                  :descriptors,:decision_date,'pending',:ts,:ts)
           ON CONFLICT(url) DO UPDATE SET title=excluded.title, matter=excluded.matter,
             registrant=excluded.registrant, case_no=excluded.case_no,
             case_key=excluded.case_key, descriptors=excluded.descriptors,
             decision_date=coalesce(excluded.decision_date, documents.decision_date),
             last_listed_at=excluded.last_listed_at""",
        {**it, "case_key": fold(it["case_no"]), "ts": ts})
    return new


def sync(client, conn: sqlite3.Connection, *, full: bool = False,
         limit: int | None = None) -> dict:
    """List (all or new) Constitutional Court decisions, then fetch pending full texts.

    `state.horizon:us` (set by `sync-ustavni --since`) caps how far back full texts are
    fetched; older decisions stay listed as 'pending' and are never downloaded.
    """
    from .sync import MAX_ATTEMPTS, sha

    ts = now()
    known = {r[0] for r in conn.execute("SELECT url FROM documents WHERE court=?", (COURT,))}
    listed = new = 0
    for it in iter_listing(client, full, known):
        listed += 1
        new += upsert(conn, it, ts)
        if listed % 500 == 0:
            conn.commit()
    conn.commit()
    log.info("ustavni: listed %d, new %d", listed, new)

    horizon = get_state(conn, f"horizon:{COURT}")
    sql = f"""SELECT id, url FROM documents WHERE court='{COURT}'
              AND (status='pending' OR (status='error' AND attempts<{MAX_ATTEMPTS}))
              AND (? IS NULL OR decision_date IS NULL OR decision_date >= ?)
              ORDER BY decision_date DESC, id"""
    if limit:
        sql += f" LIMIT {int(limit)}"
    rows = conn.execute(sql, (horizon, horizon)).fetchall()
    if horizon:
        log.info("ustavni: horizon %s, %d to fetch", horizon, len(rows))
    fetched = errors = 0
    for i, row in enumerate(rows, 1):
        try:
            r = client.get(row["url"])
            r.raise_for_status()
            text = parse_document(r.text)
            if not text:
                raise ValueError("empty body")
            conn.execute(
                """UPDATE documents SET text=?, content_hash=?, status='ok', last_error=NULL,
                   fetched_at=?, updated_at=? WHERE id=?""",
                (text, sha(text), now(), now(), row["id"]))
            fetched += 1
        except Exception as e:  # noqa: BLE001 — record and move on
            errors += 1
            log.warning("ustavni %s: %s", row["url"], e)
            conn.execute(
                "UPDATE documents SET status='error', attempts=attempts+1, last_error=? WHERE id=?",
                (str(e)[:500], row["id"]))
        conn.commit()
        if i % 100 == 0:
            log.info("ustavni: %d/%d fetched (errors %d)", i, len(rows), errors)
    return {"listed": listed, "new": new, "fetched": fetched, "errors": errors}
