"""Drafting templates for court submissions (tužbe, žalbe, krivične prijave...).

Each template is a Markdown file in templates/ with a TOML front matter between '+++' lines:
id, naziv, oblast (parnica|krivica), opis, pravni_osnov ["ZPP:192", ...], pretraga_prakse,
rokovi [...], napomene [...], [[polja]] {ime, opis, obavezno}. The body is the skeleton
with {{PLACEHOLDER}} slots that the client model fills in.
"""

from __future__ import annotations

import tomllib
from functools import lru_cache
from pathlib import Path

TEMPLATE_DIR = Path(__file__).parent / "templates"
OBLASTI = ("parnica", "krivica")
REQUIRED = ("id", "naziv", "oblast", "opis", "pravni_osnov", "polja")


class TemplateError(ValueError):
    pass


def parse_template(text: str, name: str = "?") -> dict:
    if not text.startswith("+++"):
        raise TemplateError(f"{name}: missing '+++' front matter")
    try:
        _, front, body = text.split("+++", 2)
    except ValueError as e:
        raise TemplateError(f"{name}: unterminated front matter") from e
    meta = tomllib.loads(front)
    missing = [k for k in REQUIRED if k not in meta]
    if missing:
        raise TemplateError(f"{name}: missing keys {missing}")
    if meta["oblast"] not in OBLASTI:
        raise TemplateError(f"{name}: oblast must be one of {OBLASTI}")
    from .laws import parse_ref

    for ref in meta["pravni_osnov"]:
        if parse_ref(ref) is None:
            raise TemplateError(f"{name}: bad pravni_osnov ref {ref!r} (use 'ZPP:192')")
    meta.setdefault("rokovi", [])
    meta.setdefault("napomene", [])
    meta.setdefault("pretraga_prakse", "")
    meta["body"] = body.strip() + "\n"
    return meta


@lru_cache(maxsize=1)
def load_templates() -> dict[str, dict]:
    out: dict[str, dict] = {}
    for p in sorted(TEMPLATE_DIR.glob("*.md")):
        t = parse_template(p.read_text(encoding="utf-8"), p.name)
        if t["id"] != p.stem:
            raise TemplateError(f"{p.name}: id {t['id']!r} must match file name")
        out[t["id"]] = t
    return out


def list_templates(oblast: str | None = None) -> list[dict]:
    return [{"id": t["id"], "naziv": t["naziv"], "oblast": t["oblast"], "opis": t["opis"]}
            for t in load_templates().values() if oblast in (None, t["oblast"])]


def get_template(conn, id: str, with_laws: bool = True) -> dict | None:
    t = load_templates().get(id)
    if t is None:
        return None
    out = {k: v for k, v in t.items()}
    if with_laws:
        from .laws import get_article, parse_ref

        arts, missing = [], []
        for ref in t["pravni_osnov"]:
            law, num = parse_ref(ref)
            a = get_article(conn, law, num) if conn is not None else None
            (arts.append(a) if a else missing.append(ref))
        out["clanovi"] = arts
        if missing:
            out["clanovi_nedostupni"] = missing  # laws not synced yet: run `vrhsudrs sync-laws`
    return out
