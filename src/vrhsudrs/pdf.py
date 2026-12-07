"""Download PDFs and extract their text."""

from __future__ import annotations

import hashlib
import logging
from pathlib import Path

import pymupdf

from . import config
from .http import Client
from .normalize import clean_text

log = logging.getLogger(__name__)


def pdf_path_for(url: str) -> Path:
    h = hashlib.sha1(url.encode()).hexdigest()[:16]
    return config.PDF_DIR / f"{h}.pdf"


def fingerprint(client: Client, url: str) -> str | None:
    """Cheap change detector from HEAD headers."""
    try:
        r = client.head(url)
    except Exception:
        return None
    if r.status_code >= 400:
        return None
    parts = [r.headers.get("Content-Length", ""), r.headers.get("Last-Modified", ""),
             r.headers.get("ETag", "")]
    fp = "|".join(parts)
    return fp if fp.strip("|") else None


def download(client: Client, url: str) -> tuple[Path, str | None]:
    r = client.get(url)
    r.raise_for_status()
    path = pdf_path_for(url)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(r.content)
    fp = "|".join([r.headers.get("Content-Length", str(len(r.content))),
                   r.headers.get("Last-Modified", ""), r.headers.get("ETag", "")])
    return path, fp


def extract_text(path: Path) -> str:
    with pymupdf.open(path) as doc:
        pages = [page.get_text("text") for page in doc]
    return clean_text("\n\n".join(pages))
