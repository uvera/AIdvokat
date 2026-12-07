"""Crawl the non-search parts of 'Судска пракса': bulletins, legal positions,
selected sentences, harmonization, referats, comparative practice."""

from __future__ import annotations

import logging
from dataclasses import dataclass, field
from urllib.parse import unquote, urljoin, urlparse

from selectolax.lexbor import LexborHTMLParser

from . import config
from .normalize import html_to_text

log = logging.getLogger(__name__)

# root slug -> (kind, human label)
ROOTS: dict[str, tuple[str, str]] = {
    "билтен-врховног-суда": ("bulletin", "Билтен Врховног суда"),
    "билтен-врховног-касационог-суда": ("bulletin", "Билтен Врховног касационог суда"),
    "билтен-врховног-суда-србије": ("bulletin", "Билтен Врховног суда Србије"),
    "кривична-материја-0": ("legal_position", "Правна схватања / Кривична материја"),
    "грађанска-материја-0": ("legal_position", "Правна схватања / Грађанска материја"),
    "управна-материја-0": ("legal_position", "Правна схватања / Управна материја"),
    "у-заштити-права-на-суђење-у-разумном-року-1": (
        "legal_position", "Правна схватања / Суђење у разумном року"),
    "реферати": ("referat", "Реферати"),
    "кривична-материја-2": ("sentence", "Сентенце / Кривична материја"),
    "грађанска-материја-2": ("sentence", "Сентенце / Грађанска материја"),
    "управна-материја-2": ("sentence", "Сентенце / Управна материја"),
    "заштита-права-на-суђење-у-разумном-року-0": (
        "sentence", "Сентенце / Суђење у разумном року"),
    "хоризонтално-и-вертикално-уједначавање": (
        "harmonization", "Уједначавање / Хоризонтално и вертикално"),
    "спорна-правна-питања": ("harmonization", "Уједначавање / Спорна правна питања"),
    "уједначавање-судске-праксе-апелационих-судова": (
        "harmonization", "Уједначавање / Апелациони судови"),
    "валутна-клаузула": ("comparative", "Упоредна пракса / Валутна клаузула"),
}

HOST = urlparse(config.BASE_URL).netloc
MIN_PAGE_TEXT = 300  # chars of body text for a page to count as a document
SKIP_PATH_PARTS = ("/textsize/", "solr-search-page", "/user", "/node/add", "/search")


@dataclass
class PageInfo:
    url: str
    title: str
    text: str
    pages: list[str] = field(default_factory=list)          # child page URLs
    files: list[tuple[str, str]] = field(default_factory=list)  # (url, link text)


def page_url(slug: str) -> str:
    return f"{config.BASE_URL}/sr/{slug}"


def is_file(url: str) -> bool:
    p = urlparse(url).path.lower()
    return p.endswith((".pdf", ".doc", ".docx")) or "/sites/default/files/" in p


def parse_section_page(html: str, url: str) -> PageInfo:
    tree = LexborHTMLParser(html)
    h1 = tree.css_first("h1#page-title")
    title = h1.text(strip=True) if h1 else ""
    art = tree.css_first("#block-system-main article")
    body = art.css_first(".field-name-body .field-item") if art else None
    text = html_to_text(body.html or "") if body else ""

    info = PageInfo(url=url, title=title, text=text)
    seen: set[str] = set()
    containers = ([art] if art else []) + tree.css(".region-content-aside")
    for c in containers:
        for a in c.css("a[href]"):
            href = (a.attributes.get("href") or "").strip()
            if not href or href.startswith(("#", "mailto:", "javascript:")):
                continue
            abs_url = unquote(urljoin(url, href)).split("#")[0]
            pu = urlparse(abs_url)
            if pu.netloc != HOST or abs_url in seen:
                continue
            seen.add(abs_url)
            if is_file(abs_url):
                if pu.path.lower().endswith(".pdf"):
                    info.files.append((abs_url, a.text(strip=True)))
            elif pu.path.startswith("/sr/") and not any(s in pu.path for s in SKIP_PATH_PARTS):
                info.pages.append(abs_url)
    return info
