"""Solr search listing of court decisions."""

from __future__ import annotations

import logging
import re
from collections.abc import Iterator
from urllib.parse import unquote, urlencode, urljoin

from selectolax.lexbor import LexborHTMLParser

from . import config
from .http import Client
from .normalize import parse_date, to_site_date

log = logging.getLogger(__name__)

COURTS = {
    "sc": "Врховни суд",
    "vks": "Врховни касациони суд",
    "vs": "Врховни суд Србије",
    "us": "Уставни суд",  # ustavni.sud.rs, see ustavni.py
}
VRH_COURTS = ("sc", "vks", "vs")  # courts listed on vrh.sud.rs

MATTERS = {
    "19": "Грађанска",
    "9": "Управна",
    "8": "Заштита права на суђење у разумном року",
    "33": "Кривична",
}

SEARCH_PATH = "/sr/solr-search-page/results"


def listing_url(court: str, page: int, date_from: str | None = None,
                per_page: int = config.LISTING_PAGE_SIZE, keywords: str = "") -> str:
    params = {
        "page": page,
        "court_type": court,
        "matter": "_none",
        "registrant": "_none",
        "subject_number": "",
        "date_from[date]": to_site_date(date_from) if date_from else "",
        "date_to[date]": "",
        "keywords": keywords,
        "phrase": "",
        "sorting": "by_relevance" if keywords else "by_date_down",
        "level": 0,
        "results": per_page,
    }
    return f"{config.BASE_URL}{SEARCH_PATH}?{urlencode(params)}"


_SPLIT_TITLE = re.compile(r"^(\S+\s+\d+/\d{2,4})\s*(.*)$")


def split_title(title: str) -> tuple[str, str]:
    """'Рев2 3992/2023 3.19.1.26.1.4; 3.1.2' -> ('Рев2 3992/2023', '3.19.1.26.1.4; 3.1.2')."""
    m = _SPLIT_TITLE.match(title.strip())
    if not m:
        return title.strip(), ""
    return m.group(1), m.group(2).strip()


def parse_summary(summary: str) -> dict:
    out: dict = {}
    for part in (p.strip() for p in summary.split(" / ")):
        if not part:
            continue
        if ":" in part:
            k, v = (x.strip() for x in part.split(":", 1))
            if k.startswith("Уписни"):
                out["registrant"] = v
            elif k.startswith("Бр"):
                out["number"] = v
            elif k.startswith("Датум"):
                out["decision_date"] = parse_date(v)
        elif "материја" in part.lower():
            out["matter"] = part.replace("материја", "").strip()
    return out


def parse_listing(html: str, court: str) -> list[dict]:
    tree = LexborHTMLParser(html)
    items = []
    for li in tree.css("li.search-result"):
        a = li.css_first("h3 a")
        if a is None or not a.attributes.get("href"):
            continue
        url = unquote(urljoin(config.BASE_URL, a.attributes["href"]))
        title = a.text(strip=True)
        case_no, descriptors = split_title(title)
        summ = li.css_first(".result-summary")
        meta = parse_summary(summ.text(strip=True) if summ else "")
        items.append({
            "url": url,
            "title": title,
            "case_no": case_no,
            "descriptors": descriptors,
            "court": court,
            "matter": meta.get("matter"),
            "registrant": meta.get("registrant"),
            "decision_date": meta.get("decision_date"),
        })
    return items


def iter_listing(client: Client, court: str, date_from: str | None = None,
                 per_page: int = config.LISTING_PAGE_SIZE, keywords: str = "",
                 max_items: int | None = None) -> Iterator[dict]:
    """Yield listed decisions for a court (newest first, or by relevance with keywords)."""
    seen: set[str] = set()
    page = 0
    while True:
        url = listing_url(court, page, date_from, per_page, keywords)
        r = client.get(url)
        r.raise_for_status()
        items = parse_listing(r.text, court)
        fresh = [i for i in items if i["url"] not in seen]
        log.info("listing %s page %d: %d items (%d new)", court, page, len(items), len(fresh))
        for it in fresh:
            seen.add(it["url"])
            yield it
            if max_items and len(seen) >= max_items:
                return
        # Drupal may clamp out-of-range pages to the last one → stop on no fresh items.
        if len(items) < per_page or not fresh:
            return
        page += 1
