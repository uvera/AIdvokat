"""Text normalization: Cyrillic→Latin, search folding, HTML→text, dates."""

from __future__ import annotations

import html as _html
import re
from datetime import date

_CYR = {
    "а": "a", "б": "b", "в": "v", "г": "g", "д": "d", "ђ": "đ", "е": "e", "ж": "ž",
    "з": "z", "и": "i", "ј": "j", "к": "k", "л": "l", "љ": "lj", "м": "m", "н": "n",
    "њ": "nj", "о": "o", "п": "p", "р": "r", "с": "s", "т": "t", "ћ": "ć", "у": "u",
    "ф": "f", "х": "h", "ц": "c", "ч": "č", "џ": "dž", "ш": "š",
}
_TRANS = {}
for c, l in _CYR.items():
    _TRANS[ord(c)] = l
    _TRANS[ord(c.upper())] = l[0].upper() + l[1:]

_FOLD = str.maketrans({"č": "c", "ć": "c", "š": "s", "ž": "z", "đ": "dj"})


def to_latin(s: str) -> str:
    return s.translate(_TRANS)


def fold(s: str | None) -> str:
    """Script- and diacritic-insensitive lowercase form used for search keys."""
    if not s:
        return ""
    return to_latin(s).lower().translate(_FOLD)


_DATE_RE = re.compile(r"(\d{1,2})\.\s*(\d{1,2})\.\s*(\d{4})")


def parse_date(s: str | None) -> str | None:
    """'28.10.2026.' -> '2026-10-28'."""
    if not s:
        return None
    m = _DATE_RE.search(s)
    if not m:
        return None
    d, mo, y = map(int, m.groups())
    try:
        return date(y, mo, d).isoformat()
    except ValueError:
        return None


def to_site_date(iso: str) -> str:
    """'2026-10-28' -> '28.10.2026' (format the search form expects)."""
    y, m, d = iso.split("-")
    return f"{d}.{m}.{y}"


_BLOCK_END = re.compile(r"</(p|div|h[1-6]|li|tr|table|blockquote|ul|ol|section|article)\s*>", re.I)
_BR = re.compile(r"<br\s*/?>", re.I)
_LI = re.compile(r"<li[^>]*>", re.I)
_TD = re.compile(r"</t[dh]\s*>", re.I)
_DROP = re.compile(r"<(script|style)[^>]*>.*?</\1>", re.I | re.S)
_TAG = re.compile(r"<[^>]+>")


def html_to_text(fragment: str) -> str:
    s = _DROP.sub("", fragment)
    s = _BR.sub("\n", s)
    s = _LI.sub("\n- ", s)
    s = _TD.sub(" | ", s)
    s = _BLOCK_END.sub("\n\n", s)
    s = _TAG.sub("", s)
    s = _html.unescape(s).replace("\xa0", " ")
    return clean_text(s)


def clean_text(s: str) -> str:
    lines = [re.sub(r"[ \t\r\f\v]+", " ", ln).strip() for ln in s.split("\n")]
    s = "\n".join(lines)
    return re.sub(r"\n{3,}", "\n\n", s).strip()
