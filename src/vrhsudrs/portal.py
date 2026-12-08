"""Case-law portal sudskapraksa.sud.rs (appellate, higher, Administrative, Commercial courts).

Only the search listing is behind reCAPTCHA. The user solves it in a browser and passes the
resulting JSESSIONID; we never solve or bypass the CAPTCHA. When the site asks for it again,
`CaptchaRequired` stops the run and the page cursor in `state` lets the next run resume.
Detail pages and the decision files (/download/id/N/file/odluka, .odt/.pdf) are public.

Listing: /<section>/index/perPage/100/page/N?pp=100&sort=date_asc — oldest entry first, so
already-walked pages stay stable while new entries are appended at the end.
Stored in `documents` with court='portal'; the breadcrumb (court / matter / registrant) goes
to section_path.
"""

from __future__ import annotations

import logging
import re
import sqlite3
from collections.abc import Iterator

from selectolax.lexbor import LexborHTMLParser

from .db import get_state, now, set_state
from .normalize import fold, parse_date

log = logging.getLogger(__name__)

BASE = "https://sudskapraksa.sud.rs"
COURT = "portal"
PAGE_SIZE = 100
# section -> (documents.kind, file name in the download URL)
SECTIONS = {
    "sudska-praksa": ("decision", "odluka"),
    "sentence": ("sentence", "sentenca"),
    "pravna-shvatanja": ("legal_position", "odluka"),
    "bilteni-sudske-prakse": ("bulletin", "odluka"),
}


class CaptchaRequired(Exception):
    """The portal wants a (new) CAPTCHA: the session is unverified or expired."""


def listing_url(section: str, page: int, size: int = PAGE_SIZE) -> str:
    return f"{BASE}/{section}/index/perPage/{size}/page/{page}?pp={size}&sort=date_asc"


def doc_url(section: str, nid: int) -> str:
    return f"{BASE}/{section}/{nid}"


def file_url(section: str, nid: int) -> str:
    return f"{BASE}/{section}/download/id/{nid}/file/{SECTIONS[section][1]}"


def is_captcha_page(html: str) -> bool:
    return "form-search-recaptcha-via-post" in html


def parse_total(html: str) -> int | None:
    m = re.search(r"(\d[\d.]*)\s+резултата|(\d[\d.]*)\s+rezultata", html)
    if not m:
        return None
    return int((m.group(1) or m.group(2)).replace(".", ""))


def _text(node) -> str:
    if not node:
        return ""
    html = re.sub(r'<i class="material-icons[^"]*"[^>]*>.*?</i>', "", node.html or "", flags=re.S)
    return re.sub(r"\s+", " ", LexborHTMLParser(html).text()).strip()


def parse_listing(html: str, section: str) -> list[dict]:
    kind = SECTIONS[section][0]
    out: list[dict] = []
    for item in LexborHTMLParser(html).css("div.search-result-item div.panel-body"):
        a = item.css_first("a.go-details")
        m = re.search(rf"/{section}/(\d+)", (a.attributes.get("data-href") or "") if a else "")
        if not m:
            continue
        nid = int(m.group(1))
        ps = [p for p in item.css("p") if not p.css_first("a.preview-text")]
        crumbs = [_text(x) for x in ps[0].css("a")] if ps else []
        head = _text(ps[1]) if len(ps) > 1 else ""   # 'Пресуда Гж1 2766/2023 од 10. 10. 2023.'
        title_p = item.css_first("p[style*='font-weight']")
        title = _text(title_p)[:300] if title_p else head
        cm = re.search(r"(\S+\s+\d+/\d{4})", head) if kind in ("decision", "sentence") else None
        case_no = cm.group(1) if cm else None
        reg = re.match(r"^(\S+?)\s+-\s+", crumbs[2]) if len(crumbs) > 2 else None
        out.append({
            "url": doc_url(section, nid), "kind": kind, "nid": nid,
            "title": title or head, "court": COURT,
            "matter": crumbs[1] if len(crumbs) > 1 else None,
            "registrant": reg.group(1) if reg else None,
            "case_no": case_no, "case_key": fold(case_no) if case_no else None,
            "decision_date": parse_date(head.split(" од ")[-1] if " од " in head else head),
            "section_path": " / ".join(crumbs) or None,
        })
    return out


def upsert(conn: sqlite3.Connection, it: dict, ts: str) -> bool:
    new = conn.execute("SELECT 1 FROM documents WHERE url=?", (it["url"],)).fetchone() is None
    conn.execute(
        """INSERT INTO documents(url, kind, nid, title, court, matter, registrant, case_no,
                                 case_key, decision_date, section_path, status, first_seen_at,
                                 last_listed_at)
           VALUES(:url,:kind,:nid,:title,:court,:matter,:registrant,:case_no,:case_key,
                  :decision_date,:section_path,'pending',:ts,:ts)
           ON CONFLICT(url) DO UPDATE SET title=excluded.title, matter=excluded.matter,
             registrant=excluded.registrant, case_no=excluded.case_no,
             case_key=excluded.case_key, section_path=excluded.section_path,
             decision_date=coalesce(excluded.decision_date, documents.decision_date),
             last_listed_at=excluded.last_listed_at""",
        {**it, "ts": ts})
    return new


SMALL_PAGE = 25  # fallback: some 100-item pages fail with HTTP 500 (one broken entry)


def _get_listing(client, section: str, page: int, size: int):
    """Listing HTML, or None if the site keeps answering 5xx for this page."""
    from .http import FetchError

    try:
        r = client.get(listing_url(section, page, size), attempts=2)
    except FetchError as e:
        log.warning("portal %s: page %d (size %d) failed: %s", section, page, size, e)
        return None
    r.raise_for_status()
    if is_captcha_page(r.text):
        raise CaptchaRequired(f"{section} page {page}")
    return r.text


def iter_pages(client, section: str, start: int) -> Iterator[tuple[int, int | None, list[dict]]]:
    page, last = start, None
    while last is None or page <= last:
        html = _get_listing(client, section, page, PAGE_SIZE)
        if html is None:
            # Same entries as SMALL_PAGE-sized pages; skip only the small page that still fails.
            k = PAGE_SIZE // SMALL_PAGE
            items, total = [], None
            for sub in range((page - 1) * k + 1, page * k + 1):
                h = _get_listing(client, section, sub, SMALL_PAGE)
                if h is None:
                    log.error("portal %s: skipped entries of page %d (size %d)",
                              section, sub, SMALL_PAGE)
                    continue
                total = total or parse_total(h)
                items += parse_listing(h, section)
        else:
            total = parse_total(html)
            items = parse_listing(html, section)
        if total is not None:
            last = max(1, -(-total // PAGE_SIZE))
        yield page, total, items
        if not items and html is not None:
            return
        page += 1


def list_links(client, conn: sqlite3.Connection, section: str, *, restart: bool = False) -> dict:
    """Walk the listing of one section from the saved page cursor; returns counts."""
    key = f"portal:page:{section}"
    start = 1 if restart else int(get_state(conn, key) or 1)
    ts = now()
    listed = new = 0
    for page, total, items in iter_pages(client, section, start):
        for it in items:
            listed += 1
            new += upsert(conn, it, ts)
        # Resume from this page next time: the last page may still be filling up.
        set_state(conn, key, str(page))
        conn.commit()
        if page % 10 == 0 or page == start:
            log.info("portal %s: page %d (%s on site), listed %d, new %d",
                     section, page, total, listed, new)
    return {"section": section, "listed": listed, "new": new}


# ---- full texts (public, no cookie) ----

_ODT_BREAK = re.compile(r"<text:(?:p|h)\b[^>]*/>|</text:(?:p|h)>|<text:line-break/>")
_ODT_SPACE = re.compile(r'<text:s(?: text:c="(\d+)")?/>')
_DOCX_BREAK = re.compile(r"</w:p>|<w:br/>")


def file_to_text(data: bytes, content_type: str = "") -> str:
    """Text of a downloaded decision file: .odt, .docx or .pdf (by magic bytes)."""
    import html as _html
    import io
    import zipfile

    from .normalize import clean_text

    if data[:4] == b"%PDF":
        import pymupdf

        with pymupdf.open(stream=data, filetype="pdf") as doc:
            return clean_text("\n\n".join(p.get_text("text") for p in doc))
    if data[:2] == b"PK":
        with zipfile.ZipFile(io.BytesIO(data)) as z:
            names = z.namelist()
            if "content.xml" in names:
                xml = z.read("content.xml").decode("utf-8")
                xml = xml.split("<office:body>", 1)[-1]
                xml = _ODT_SPACE.sub(lambda m: " " * int(m.group(1) or 1), xml)
                xml = xml.replace("<text:tab/>", "\t")
                xml = _ODT_BREAK.sub("\n", xml)
            elif "word/document.xml" in names:
                xml = _DOCX_BREAK.sub("\n", z.read("word/document.xml").decode("utf-8"))
            else:
                raise ValueError(f"unknown zip document: {names[:5]}")
        return clean_text(_html.unescape(re.sub(r"<[^>]+>", "", xml)))
    if data[:8] == b"\xd0\xcf\x11\xe0\xa1\xb1\x1a\xe1" or data[:5] == b"{\\rtf":
        return clean_text(_soffice_text(data))
    raise ValueError(f"unsupported file type {content_type!r} ({data[:8]!r})")


def _soffice_text(data: bytes) -> str:
    """Old Word .doc / .rtf -> text via LibreOffice headless (separate profile per call)."""
    import shutil
    import subprocess
    import tempfile
    from pathlib import Path

    exe = shutil.which("soffice") or shutil.which("libreoffice")
    if not exe:
        raise ValueError("legacy .doc/.rtf needs LibreOffice (soffice) installed")
    with tempfile.TemporaryDirectory() as tmp:
        src = Path(tmp) / "in.doc"
        src.write_bytes(data)
        subprocess.run(
            [exe, f"-env:UserInstallation=file://{tmp}/profile", "--headless",
             "--convert-to", "txt:Text (encoded):UTF8", "--outdir", tmp, str(src)],
            check=True, capture_output=True, timeout=120)
        return (Path(tmp) / "in.txt").read_text(encoding="utf-8-sig", errors="replace")


def section_of(url: str) -> str:
    return url[len(BASE) + 1:].split("/", 1)[0]


NEEDS_OCR = "scan: needs OCR"


def doc_year(title: str | None) -> str | None:
    """Year of an undated item (bulletins: 'Број билтена: 2-3/2018', '... број 2019-1')."""
    years = re.findall(r"(?<!\d)((?:19|20)\d\d)(?!\d)", title or "")
    return years[-1] if years else None


def drop_duplicates(conn: sqlite3.Connection, skip_supreme: bool = True) -> None:
    """Mark portal items we already have elsewhere as 'removed' (text dropped).

    - Supreme Court items: already from vrh.sud.rs.
    - Sentences whose nid is also a decision in sudska-praksa: same document, same file.
    """
    if skip_supreme:
        n = conn.execute(
            """UPDATE documents SET status='removed', last_error='duplicate: vrh.sud.rs'
               WHERE court=? AND status IN ('pending','error') AND section_path LIKE 'Врховни%'""",
            (COURT,)).rowcount
        if n:
            log.info("portal: %d Supreme Court items skipped (already from vrh.sud.rs)", n)
    n = conn.execute(
        """UPDATE documents SET status='removed', text=NULL, content_hash=NULL,
                  last_error='duplicate: sudska-praksa'
           WHERE court=:c AND kind='sentence' AND status!='removed'
           AND nid IN (SELECT nid FROM documents WHERE court=:c AND kind='decision')""",
        {"c": COURT}).rowcount
    if n:
        from .chunk import delete_chunks
        from .db import vec_table_exists

        vec = vec_table_exists(conn)
        for (doc_id,) in conn.execute(
                """SELECT DISTINCT document_id FROM chunks WHERE document_id IN (SELECT id FROM
                   documents WHERE court=? AND last_error='duplicate: sudska-praksa')""",
                (COURT,)).fetchall():
            delete_chunks(conn, doc_id, vec)
        log.info("portal: %d sentences are the same documents as decisions; skipped", n)
    conn.commit()


def fetch_pending(client, conn: sqlite3.Connection, *, sections: list[str] | None = None,
                  skip_supreme: bool = True, limit: int | None = None) -> dict:
    """Download files of listed portal documents (status pending / retryable error).

    skip_supreme: everything from the Supreme Court (decisions, bulletins, sentences, legal
    positions) already comes from vrh.sud.rs; mark it 'removed' instead of downloading it.
    `state.horizon:portal` (set by `portal-fetch --since`): older items stay 'pending' and are
    never downloaded; undated ones (bulletins) go by the year in the title.
    """
    from .sync import MAX_ATTEMPTS, sha

    drop_duplicates(conn, skip_supreme)
    horizon = get_state(conn, f"horizon:{COURT}")
    conn.create_function("doc_year", 1, doc_year, deterministic=True)
    secs = sections or list(SECTIONS)
    params = {"c": COURT, "h": horizon, **{f"s{i}": x for i, x in enumerate(secs)}}
    in_secs = ",".join(f":s{i}" for i in range(len(secs)))
    sql = f"""SELECT id, url, nid FROM documents WHERE court=:c
              AND (status='pending' OR (status='error' AND attempts<{MAX_ATTEMPTS}))
              AND substr(url, {len(BASE) + 2}, instr(substr(url, {len(BASE) + 2}), '/') - 1)
                  IN ({in_secs})
              AND (:h IS NULL OR coalesce(decision_date, doc_year(title) || '-12-31') >= :h)
              ORDER BY decision_date DESC, id"""
    if limit:
        sql += f" LIMIT {int(limit)}"
    rows = conn.execute(sql, params).fetchall()
    if horizon:
        log.info("portal: horizon %s", horizon)
    log.info("portal: %d to fetch", len(rows))
    fetched = errors = scans = 0
    for i, row in enumerate(rows, 1):
        try:
            r = client.get(file_url(section_of(row["url"]), row["nid"]))
            if r.status_code == 404:
                # No file on the portal (e.g. ECtHR entries are only a link): nothing to retry.
                conn.execute("""UPDATE documents SET status='removed', last_error='no file on portal'
                                WHERE id=?""", (row["id"],))
                conn.commit()
                continue
            r.raise_for_status()
            text = file_to_text(r.content, r.headers.get("content-type", ""))
            if not text:
                # Scanned PDF (images only): no point retrying until an OCR pass exists.
                scans += 1
                log.info("portal %s: %s", row["url"], NEEDS_OCR)
                conn.execute("""UPDATE documents SET status='error', attempts=?, last_error=?
                                WHERE id=?""", (MAX_ATTEMPTS, NEEDS_OCR, row["id"]))
                conn.commit()
                continue
            conn.execute(
                """UPDATE documents SET text=?, content_hash=?, status='ok', last_error=NULL,
                   fetched_at=?, updated_at=? WHERE id=?""",
                (text, sha(text), now(), now(), row["id"]))
            fetched += 1
        except Exception as e:  # noqa: BLE001 — record and move on
            errors += 1
            log.warning("portal %s: %s", row["url"], e)
            conn.execute(
                "UPDATE documents SET status='error', attempts=attempts+1, last_error=? WHERE id=?",
                (str(e)[:500], row["id"]))
        conn.commit()
        if i % 100 == 0:
            log.info("portal: %d/%d (errors %d, scans %d)", i, len(rows), errors, scans)
    return {"fetched": fetched, "errors": errors, "scans_need_ocr": scans}


# ---- OCR for scanned PDFs ----

OCR_LANGS = "srp+srp_latn"
OCR_DPI = 300


def ocr_pdf(data: bytes) -> str:
    """Text of an image-only PDF: each page rendered to PNG and read by tesseract."""
    import os
    import subprocess

    import pymupdf

    from .normalize import clean_text

    env = {**os.environ, "OMP_THREAD_LIMIT": "1"}  # parallelism comes from worker processes
    pages = []
    with pymupdf.open(stream=data, filetype="pdf") as doc:
        for page in doc:
            png = page.get_pixmap(dpi=OCR_DPI, colorspace=pymupdf.csGRAY).tobytes("png")
            r = subprocess.run(["tesseract", "stdin", "stdout", "-l", OCR_LANGS],
                               input=png, capture_output=True, check=True, env=env, timeout=300)
            pages.append(r.stdout.decode("utf-8", errors="replace"))
    return clean_text("\n\n".join(pages))


def ocr_pending(client, conn: sqlite3.Connection, *, workers: int = 4,
                limit: int | None = None) -> dict:
    """Download scanned PDFs marked NEEDS_OCR (polite rate) and OCR them in a process pool."""
    from concurrent.futures import FIRST_COMPLETED, ProcessPoolExecutor, wait

    from .sync import sha

    drop_duplicates(conn)
    sql = "SELECT id, url, nid FROM documents WHERE court=? AND status='error' AND last_error=?"
    sql += " ORDER BY decision_date DESC, id"
    if limit:
        sql += f" LIMIT {int(limit)}"
    rows = conn.execute(sql, (COURT, NEEDS_OCR)).fetchall()
    log.info("portal: %d scans to OCR with %d workers", len(rows), workers)
    done = failed = 0

    def collect(futs: dict, block_until: int) -> None:
        nonlocal done, failed
        while len(futs) > block_until:
            finished, _ = wait(futs, return_when=FIRST_COMPLETED)
            for f in finished:
                doc_id, url = futs.pop(f)
                try:
                    text = f.result()
                    if not text:
                        raise ValueError("OCR produced no text")
                    conn.execute(
                        """UPDATE documents SET text=?, content_hash=?, status='ok',
                           last_error=NULL, fetched_at=?, updated_at=? WHERE id=?""",
                        (text, sha(text), now(), now(), doc_id))
                    done += 1
                except Exception as e:  # noqa: BLE001
                    failed += 1
                    log.warning("portal OCR %s: %s", url, e)
                    conn.execute("UPDATE documents SET last_error=? WHERE id=?",
                                 (f"OCR failed: {e}"[:500], doc_id))
                conn.commit()
                if (done + failed) % 50 == 0:
                    log.info("portal OCR: %d/%d done (failed %d)", done + failed, len(rows), failed)

    with ProcessPoolExecutor(max_workers=workers) as pool:
        futs: dict = {}
        for row in rows:
            try:
                r = client.get(file_url(section_of(row["url"]), row["nid"]))
                r.raise_for_status()
            except Exception as e:  # noqa: BLE001
                failed += 1
                log.warning("portal OCR download %s: %s", row["url"], e)
                continue
            futs[pool.submit(ocr_pdf, r.content)] = (row["id"], row["url"])
            collect(futs, block_until=workers * 2)  # bounded queue: keeps memory flat
        collect(futs, block_until=0)
    return {"ocr_ok": done, "ocr_failed": failed}
