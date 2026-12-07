"""Parse a single court-practice node page."""

from __future__ import annotations

import re
from urllib.parse import urljoin

from selectolax.lexbor import LexborHTMLParser

from . import config
from .normalize import html_to_text


def parse_page(html: str) -> dict:
    """Extract nid, title, body text and attachment links from a Drupal node page."""
    tree = LexborHTMLParser(html)
    out: dict = {"nid": None, "title": None, "text": "", "pdf_url": None}

    art = tree.css_first("article[id^=node-]")
    if art is not None:
        m = re.match(r"node-(\d+)", art.attributes.get("id") or "")
        if m:
            out["nid"] = int(m.group(1))

    h1 = tree.css_first("h1#page-title")
    if h1 is not None:
        out["title"] = h1.text(strip=True)

    body = (art or tree).css_first(".field-name-body .field-item")
    if body is not None:
        out["text"] = html_to_text(body.html or "")

    dl = tree.css_first("a.files-download-link")
    if dl is not None and dl.attributes.get("href"):
        out["pdf_url"] = urljoin(config.BASE_URL, dl.attributes["href"])
    return out
