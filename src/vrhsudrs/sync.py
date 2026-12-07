"""Orchestration: listing sweeps, fetch queue, section crawl, run bookkeeping."""

from __future__ import annotations

import hashlib
import logging
import sqlite3
from collections import deque
from dataclasses import asdict, dataclass
from datetime import date, timedelta

from . import config, pdf
from .db import get_state, now, set_state
from .decision import parse_page
from .http import Client
from .listing import COURTS, iter_listing, VRH_COURTS
from .normalize import fold
from .sections import MIN_PAGE_TEXT, ROOTS, page_url, parse_section_page

log = logging.getLogger(__name__)

MAX_ATTEMPTS = 5
SECTION_MAX_DEPTH = 4


@dataclass
class Stats:
    listed: int = 0
    new_docs: int = 0
    fetched: int = 0
    updated: int = 0
    removed: int = 0
    errors: int = 0

    def __iadd__(self, o: "Stats") -> "Stats":
        for k, v in asdict(o).items():
            setattr(self, k, getattr(self, k) + v)
        return self


def sha(text: str) -> str:
    return hashlib.sha256(text.encode()).hexdigest()


# ---------------------------------------------------------------- listing

def upsert_listed(conn: sqlite3.Connection, it: dict, ts: str) -> bool:
    exists = conn.execute("SELECT 1 FROM documents WHERE url=?", (it["url"],)).fetchone()
    conn.execute(
        """INSERT INTO documents(url, kind, title, court, matter, registrant, case_no, case_key,
                                 descriptors, decision_date, status, first_seen_at, last_listed_at)
           VALUES(:url,'decision',:title,:court,:matter,:registrant,:case_no,:case_key,
                  :descriptors,:decision_date,'pending',:ts,:ts)
           ON CONFLICT(url) DO UPDATE SET
             kind='decision',
             title=excluded.title, court=excluded.court,
             matter=coalesce(excluded.matter, documents.matter),
             registrant=coalesce(excluded.registrant, documents.registrant),
             case_no=excluded.case_no, case_key=excluded.case_key,
             descriptors=excluded.descriptors,
             decision_date=coalesce(excluded.decision_date, documents.decision_date),
             last_listed_at=excluded.last_listed_at,
             status=CASE WHEN documents.status='removed' THEN 'pending' ELSE documents.status END,
             removed_at=NULL""",
        {**it, "case_key": fold(it["case_no"]), "ts": ts},
    )
    return not exists


def sync_listing(client: Client, conn: sqlite3.Connection, courts: list[str],
                 full: bool) -> Stats:
    """Diff the site's decision listing against the DB.

    Incremental mode lists only decisions dated on/after
    (newest known decision date - LOOKBACK_DAYS) per court — the reference date.
    Full mode lists everything and marks unlisted decisions as removed.
    """
    st = Stats()
    for court in courts:
        ref_key = f"max_decision_date:{court}"
        ref = get_state(conn, ref_key)
        horizon = get_state(conn, "horizon")  # set by `backfill --since`; nothing older is kept
        date_from = horizon
        if not full and ref:
            inc = (date.fromisoformat(ref) - timedelta(days=config.LOOKBACK_DAYS)).isoformat()
            date_from = max(inc, horizon) if horizon else inc
        ts = now()
        log.info("listing %s (%s)", COURTS[court], f"from {date_from}" if date_from else "full")
        newest = ref
        n = 0
        for it in iter_listing(client, court, date_from):
            n += 1
            if upsert_listed(conn, it, ts):
                st.new_docs += 1
            d = it.get("decision_date")
            if d and (newest is None or d > newest):
                newest = d
            if n % 500 == 0:
                conn.commit()
        st.listed += n
        if newest:
            set_state(conn, ref_key, newest)
        if full:
            prev = conn.execute(
                """SELECT count(*) FROM documents WHERE kind='decision' AND court=?
                   AND status!='removed' AND (? IS NULL OR decision_date >= ?)""",
                (court, horizon, horizon)).fetchone()[0]
            # Safety: don't mass-remove if the listing came back suspiciously short.
            if n >= 0.9 * prev:
                cur = conn.execute(
                    """UPDATE documents SET status='removed', removed_at=?
                       WHERE kind='decision' AND court=? AND status!='removed'
                         AND (last_listed_at IS NULL OR last_listed_at < ?)
                         AND (? IS NULL OR decision_date >= ?)""",
                    (ts, court, ts, horizon, horizon))
                st.removed += cur.rowcount
            else:
                log.warning("listing for %s returned %d < 90%% of %d known; skip removal", court, n, prev)
        conn.commit()
    return st


# ---------------------------------------------------------------- decisions

def _pending(conn: sqlite3.Connection, where: str, limit: int | None, order: str):
    sql = f"""SELECT id, url FROM documents
              WHERE {where} AND (status='pending' OR (status='error' AND attempts<{MAX_ATTEMPTS}))
              ORDER BY {order}"""
    if limit:
        sql += f" LIMIT {int(limit)}"
    return conn.execute(sql).fetchall()


def fetch_decisions(client: Client, conn: sqlite3.Connection, limit: int | None = None,
                    courts: list[str] | None = None, ids: list[int] | None = None) -> Stats:
    st = Stats()
    where = "kind='decision'"
    # only vrh.sud.rs courts: Constitutional Court pages need ustavni.parse_document
    where += " AND court IN (%s)" % ",".join(
        f"'{c}'" for c in (courts or VRH_COURTS) if c in VRH_COURTS)
    if ids is not None:
        where += " AND id IN (%s)" % (",".join(str(int(i)) for i in ids) or "NULL")
    else:
        horizon = get_state(conn, "horizon")
        if horizon:
            where += f" AND decision_date >= '{date.fromisoformat(horizon).isoformat()}'"
    rows = _pending(conn, where, limit, "decision_date DESC, id")
    log.info("fetching %d decisions", len(rows))
    for i, row in enumerate(rows, 1):
        try:
            r = client.get(row["url"])
            if r.status_code == 404:
                raise ValueError("HTTP 404")
            r.raise_for_status()
            p = parse_page(r.text)
            if not p["text"]:
                raise ValueError("empty body")
            h = sha(p["text"])
            old = conn.execute("SELECT content_hash FROM documents WHERE id=?", (row["id"],)).fetchone()
            conn.execute(
                """UPDATE documents SET nid=?, text=?, content_hash=?, status='ok', last_error=NULL,
                   fetched_at=?, updated_at=CASE WHEN content_hash IS ? THEN updated_at ELSE ? END
                   WHERE id=?""",
                (p["nid"], p["text"], h, now(), h, now(), row["id"]))
            st.fetched += 1
            if old and old[0] and old[0] != h:
                st.updated += 1
        except Exception as e:  # noqa: BLE001 — record and move on
            st.errors += 1
            log.warning("decision %s: %s", row["url"], e)
            conn.execute(
                "UPDATE documents SET status='error', attempts=attempts+1, last_error=? WHERE id=?",
                (str(e)[:500], row["id"]))
        conn.commit()
        if i % 100 == 0:
            log.info("decisions: %d/%d (errors %d)", i, len(rows), st.errors)
    return st


def prefetch_keywords(client: Client, conn: sqlite3.Connection, keywords: str,
                      courts: list[str], max_per_court: int = 100) -> Stats:
    """Use the site's own search (Cyrillic works best) to fetch a topic ahead of the backfill."""
    st = Stats()
    ts = now()
    ids: list[int] = []
    for court in courts:
        for it in iter_listing(client, court, keywords=keywords,
                               per_page=min(100, max_per_court), max_items=max_per_court):
            st.listed += 1
            st.new_docs += upsert_listed(conn, it, ts)
            ids.append(conn.execute("SELECT id FROM documents WHERE url=?", (it["url"],)).fetchone()[0])
        conn.commit()
    st += fetch_decisions(client, conn, courts=courts, ids=ids)
    return st


# ---------------------------------------------------------------- sections

def _upsert_section_doc(conn: sqlite3.Connection, url: str, kind: str, title: str,
                        section_path: str, text: str | None) -> tuple[bool, bool]:
    """Returns (is_new, changed). text=None means a file not fetched yet."""
    row = conn.execute("SELECT id, kind, content_hash FROM documents WHERE url=?", (url,)).fetchone()
    if row and row["kind"] == "decision":
        return False, False
    ts = now()
    if text is None:  # PDF placeholder
        if row:
            conn.execute("UPDATE documents SET last_listed_at=? WHERE id=?", (ts, row["id"]))
            return False, False
        conn.execute(
            """INSERT INTO documents(url, kind, title, section_path, status, first_seen_at, last_listed_at)
               VALUES(?,?,?,?, 'pending', ?, ?)""", (url, kind, title, section_path, ts, ts))
        return True, False
    h = sha(text)
    if row:
        changed = row["content_hash"] != h
        conn.execute(
            """UPDATE documents SET title=?, section_path=?, text=?, content_hash=?, status='ok',
               fetched_at=?, last_listed_at=?, updated_at=CASE WHEN ? THEN ? ELSE updated_at END
               WHERE id=?""",
            (title, section_path, text, h, ts, ts, changed, ts, row["id"]))
        return False, changed
    conn.execute(
        """INSERT INTO documents(url, kind, title, section_path, text, content_hash, status,
                                 first_seen_at, last_listed_at, fetched_at, updated_at)
           VALUES(?,?,?,?,?,?,'ok',?,?,?,?)""",
        (url, kind, title, section_path, text, h, ts, ts, ts, ts))
    return True, False


def crawl_sections(client: Client, conn: sqlite3.Connection,
                   roots: list[str] | None = None) -> Stats:
    st = Stats()
    visited: set[str] = set()
    for slug in roots or list(ROOTS):
        kind, label = ROOTS[slug]
        q: deque[tuple[str, int, str]] = deque([(page_url(slug), 0, label)])
        while q:
            url, depth, path = q.popleft()
            if url in visited:
                continue
            visited.add(url)
            try:
                r = client.get(url)
                r.raise_for_status()
            except Exception as e:  # noqa: BLE001
                st.errors += 1
                log.warning("section %s: %s", url, e)
                continue
            if "node-court-practice" in r.text[:200000] and depth > 0:
                continue  # an individual decision; the listing covers those
            info = parse_section_page(r.text, url)
            here = path if depth == 0 else f"{path} / {info.title}"
            st.listed += 1
            if len(info.text) >= MIN_PAGE_TEXT:
                new, changed = _upsert_section_doc(conn, url, kind, info.title, here, info.text)
                st.new_docs += new
                st.updated += changed
            for furl, ftext in info.files:
                new, _ = _upsert_section_doc(conn, furl, kind, ftext or info.title, here, None)
                st.new_docs += new
            if depth < SECTION_MAX_DEPTH:
                for purl in info.pages:
                    if purl not in visited:
                        q.append((purl, depth + 1, here))
            conn.commit()
        log.info("section %s done (visited %d pages so far)", label, len(visited))
    return st


def refresh_pdfs(client: Client, conn: sqlite3.Connection, check_changes: bool,
                 limit: int | None = None) -> Stats:
    """Download pending PDFs; optionally HEAD-check known ones and re-queue changed."""
    st = Stats()
    pdf_where = "kind!='decision' AND lower(url) LIKE '%.pdf'"
    if check_changes:
        for row in conn.execute(
                f"SELECT id, url, source_etag FROM documents WHERE {pdf_where} AND status='ok'").fetchall():
            fp = pdf.fingerprint(client, row["url"])
            if fp and row["source_etag"] and fp != row["source_etag"]:
                conn.execute("UPDATE documents SET status='pending' WHERE id=?", (row["id"],))
        conn.commit()
    rows = _pending(conn, pdf_where, limit, "id")
    log.info("fetching %d PDFs", len(rows))
    for row in rows:
        try:
            path, fp = pdf.download(client, row["url"])
            text = pdf.extract_text(path)
            h = sha(text)
            old = conn.execute("SELECT content_hash FROM documents WHERE id=?", (row["id"],)).fetchone()
            note = None if len(text) >= 50 else "no text layer (scanned PDF?)"
            conn.execute(
                """UPDATE documents SET text=?, content_hash=?, pdf_path=?, source_etag=?, status='ok',
                   last_error=?, fetched_at=?, updated_at=? WHERE id=?""",
                (text, h, str(path), fp, note, now(), now(), row["id"]))
            st.fetched += 1
            if old and old[0] and old[0] != h:
                st.updated += 1
        except Exception as e:  # noqa: BLE001
            st.errors += 1
            log.warning("pdf %s: %s", row["url"], e)
            conn.execute(
                "UPDATE documents SET status='error', attempts=attempts+1, last_error=? WHERE id=?",
                (str(e)[:500], row["id"]))
        conn.commit()
    return st


# ---------------------------------------------------------------- runs

def record_run(conn: sqlite3.Connection, mode: str, started: str, st: Stats, note: str = "") -> None:
    conn.execute(
        """INSERT INTO runs(mode, started_at, finished_at, listed, new_docs, fetched, updated,
                            removed, errors, note) VALUES(?,?,?,?,?,?,?,?,?,?)""",
        (mode, started, now(), st.listed, st.new_docs, st.fetched, st.updated, st.removed,
         st.errors, note))
    set_state(conn, f"last_success_at:{mode}", now())
    conn.commit()

