"""Runtime configuration (env-overridable)."""

import os
from pathlib import Path

BASE_URL = "https://www.vrh.sud.rs"

_PROJECT_ROOT = Path(__file__).resolve().parents[2]


def _default_data_dir() -> Path:
    """data/ next to the source tree, or next to the bundle on Windows.

    In the Windows bundle the package lives at <home>/src/vrhsudrs, so
    parents[2] is <home>/src and the sibling data/ is one level up. install.py
    sets VRHSUDRS_DATA explicitly; this keeps `vrhsudrs.cmd` working if it does
    not.
    """
    if (_PROJECT_ROOT / "data").is_dir():
        return _PROJECT_ROOT / "data"
    if (_PROJECT_ROOT.parent / "data").is_dir():
        return _PROJECT_ROOT.parent / "data"
    return _PROJECT_ROOT / "data"


DATA_DIR = Path(os.environ["VRHSUDRS_DATA"]) if os.environ.get("VRHSUDRS_DATA") \
    else _default_data_dir()
DB_PATH = DATA_DIR / "vrhsudrs.db"
PDF_DIR = DATA_DIR / "pdf"

# Seconds between requests (± jitter). robots.txt asks for 10; user chose ~2.5.
DELAY = float(os.environ.get("VRHSUDRS_DELAY", "2.5"))
USER_AGENT = os.environ.get(
    "VRHSUDRS_UA", "vrhsudrs/0.1 (legal research scraper; low request rate)"
)

# Listing page size; site accepts 10/25/50/100/250/500/1000.
LISTING_PAGE_SIZE = int(os.environ.get("VRHSUDRS_PAGE_SIZE", "1000"))
# Incremental sync re-lists decisions from (newest known decision date - lookback).
LOOKBACK_DAYS = int(os.environ.get("VRHSUDRS_LOOKBACK_DAYS", "90"))

EMBED_MODEL = os.environ.get("VRHSUDRS_EMBED_MODEL", "intfloat/multilingual-e5-small")

# Chunking (characters). 1500 Cyrillic chars ≈ 450 tokens, under the 512-token limit of e5 models.
CHUNK_CHARS = int(os.environ.get("VRHSUDRS_CHUNK_CHARS", "1500"))
CHUNK_OVERLAP = int(os.environ.get("VRHSUDRS_CHUNK_OVERLAP", "200"))
