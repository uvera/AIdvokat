"""Consolidated law texts from the official Legal Information System (pravno-informacioni-sistem.rs).

Flow: title search (di.../REG/advancedSearch) -> act id + html uuid -> viewdoc HTML -> articles.
The site is a SPA; these are the JSON/HTML endpoints its frontend calls.
"""

from __future__ import annotations

import hashlib
import json
import logging
import re
import sqlite3
from dataclasses import dataclass

from selectolax.lexbor import LexborHTMLParser

from . import db
from .normalize import fold

log = logging.getLogger(__name__)

SEARCH_URL = "https://di.pravno-informacioni-sistem.rs/REG/advancedSearch"
VIEWDOC_URL = "https://reg.pravno-informacioni-sistem.rs/api/viewdoc"
PIS_URL = "https://www.pravno-informacioni-sistem.rs"


@dataclass(frozen=True)
class Law:
    code: str
    title: str  # exact base title as in the PIS register (Cyrillic)


LAWS: dict[str, Law] = {l.code: l for l in [
    Law("ZPP", "Закон о парничном поступку"),
    Law("ZOO", "Закон о облигационим односима"),
    Law("ZKP", "Законик о кривичном поступку"),
    Law("KZ", "Кривични законик"),
    Law("ZVP", "Закон о ванпарничном поступку"),
    Law("ZIO", "Закон о извршењу и обезбеђењу"),
    Law("ZUS", "Закон о уређењу судова"),
    Law("ZST", "Закон о судским таксама"),
    Law("ZOSPO", "Закон о основама својинскоправних односа"),
    Law("PZ", "Породични закон"),
    Law("ZON", "Закон о наслеђивању"),
    Law("ZR", "Закон о раду"),
    Law("ZPPPA", "Закон о посредовању у решавању спорова"),
]}

ALIASES = {
    "ZAKONOPARNICNOMPOSTUPKU": "ZPP", "ZAKONIKOKRIVICNOMPOSTUPKU": "ZKP",
    "ZAKONOOBLIGACIONIMODNOSIMA": "ZOO", "KRIVICNIZAKONIK": "KZ", "KZS": "KZ",
}


def resolve_code(name: str) -> str | None:
    """'ZPP', 'зпп', 'Zakon o parničnom postupku' -> 'ZPP'."""
    key = re.sub(r"[^a-z]", "", fold(name)).upper()
    if key in LAWS:
        return key
    if key in ALIASES:
        return ALIASES[key]
    for law in LAWS.values():
        if re.sub(r"[^a-z]", "", fold(law.title)).upper() == key:
            return law.code
    return None


# ---------------------------------------------------------------- parsing

# PIS text sometimes mixes Latin look-alikes into Cyrillic ("Члaн" with Latin a)
_ART = re.compile(r"^Ч[лl][аa][нn]\s+(\d+[а-шa-z]?)\s*\.?\s*\**$", re.I)
# editorial notes: footnotes "*Службени гласник...", "Брисан је ... (види члан ...)"
_NOTE = re.compile(r"^\*|^Брисан[а-я]* (је|су) (наслов|назив)")
_RANGE = re.compile(r"^Чл\.\s*(\d+)\.?\s*(?:[–-]|до)\s*(\d+)\.?$")  # "Чл. 118–120." (deleted block)
_END = "одредбе које нису унете"
_SECTION = re.compile(r"^(Глава|Део|Одељак|Одсек|Пододсек|ДЕО|ГЛАВА)\b|^[IVXLC]+\.?\s|^\d+\.\s+[А-ШЂЈЉЊЋЏ]|^[а-ш][.)]\s+[А-ШЂЈЉЊЋЏ]")
_LAT2CYR = str.maketrans("abvgdeziklmnoprstuf", "абвгдезиклмнопрстуф")
_SKIP_CLASSES = {"redakcijskipreciscentekst"}


def _clean(s: str) -> str:
    return re.sub(r"\s+", " ", s.replace("\xa0", " ")).strip()


def _is_heading(s: str) -> bool:
    if re.match(r"^(Брисан|Престао|Престала|Престало|Престали)", s):
        return False
    return 0 < len(s) <= 160 and not re.search(r"[.;:,]$", s) and not re.match(r"^\(?\d+\)", s)


def _is_section(s: str) -> bool:
    if len(s) > 160 or re.search(r"[;:,]$", s):
        return False
    letters = [c for c in s if c.isalpha()]
    return bool(_SECTION.match(s)) or (len(letters) > 3 and all(c.isupper() for c in letters))


def parse_articles(html: str) -> list[dict]:
    """Split a PIS consolidated-text HTML into articles.

    Works for both markups seen on PIS: modern (<p class="clan">Члан 1.</p>) and old
    Word-exported acts (<p class="MsoNormal">...Члан 154.</p>). Returns
    [{num, heading, section, text}] in document order; duplicate numbers keep the first.
    """
    tree = LexborHTMLParser(html)
    paras: list[str] = []
    for p in tree.css("p"):
        cls = set((p.attributes.get("class") or "").split())
        t = _clean(p.text()).rstrip("*").strip()
        if cls & _SKIP_CLASSES:
            continue
        if _END in t.lower():
            break
        if t and not t.startswith("Преузето са") and not _NOTE.match(t):
            # inline '*' marks amended words ("десет* година"); drop it
            paras.append(re.sub(r"\s*\*+", "", t).strip())

    arts: list[dict] = []
    cur: dict | None = None
    glava, sub = "", ""
    for i, t in enumerate(paras):
        r = _RANGE.match(t)
        if r:  # deleted range: one entry per article, body = following note
            note = paras[i + 1] if i + 1 < len(paras) else "Брисани"
            section = " — ".join(x for x in (glava, sub) if x)
            for n in range(int(r.group(1)), int(r.group(2)) + 1):
                arts.append({"num": str(n), "heading": "", "section": section, "body": [note]})
            cur = None
            continue
        if cur is None and i and _RANGE.match(paras[i - 1]):
            continue  # the note already consumed above
        m = _ART.match(t)
        if m:
            heading = ""
            prev = paras[i - 1] if i else ""
            if prev and _is_heading(prev) and not _ART.match(prev) and not _is_section(prev):
                heading = prev
                if cur and cur["body"] and cur["body"][-1] == prev:
                    cur["body"].pop()
            section = " — ".join(x for x in (glava, sub) if x)
            cur = {"num": m.group(1).lower().translate(_LAT2CYR), "heading": heading, "section": section, "body": []}
            arts.append(cur)
            continue
        if _is_section(t):
            if re.match(r"^(Глава|Део|ГЛАВА|ДЕО)\b", t):
                glava, sub = t, ""
            else:
                sub = t
            continue
        if cur is not None:
            cur["body"].append(t)

    out, seen = [], set()
    for a in arts:
        if a["num"] in seen or not a["body"]:
            continue
        seen.add(a["num"])
        out.append({"num": a["num"], "heading": a["heading"], "section": a["section"],
                    "text": "\n".join(a["body"])})
    return out


# ---------------------------------------------------------------- fetching

def find_act(client, law: Law) -> dict | None:
    """Look up the current consolidated act by exact base title."""
    r = client.request("POST", SEARCH_URL, json={
        "l": [-1, -1, -1, -1, -1], "pau": None, "aids": [], "dids": [],
        "tmo": True, "bmo": True, "limit": 20, "tk": law.title})
    r.raise_for_status()
    for it in r.json().get("result", []):
        base = it["title"].split(":")[0].strip()
        if fold(base) == fold(law.title):
            return it
    return None


def fetch_law(client, law: Law) -> tuple[dict, str]:
    act = find_act(client, law)
    if act is None:
        raise LookupError(f"{law.code}: '{law.title}' not found on PIS")
    r = client.get(VIEWDOC_URL, params={"uuid": act["uuid"], "regactid": act["id"],
                                        "doctype": "reg"})
    r.raise_for_status()
    return act, r.text


def store_law(conn: sqlite3.Connection, law: Law, act: dict, html: str) -> int:
    arts = parse_articles(html)
    if not arts:
        raise ValueError(f"{law.code}: no articles parsed")
    # hash the parsed result, so parser fixes also refresh stored articles
    h = hashlib.sha256(json.dumps(arts, ensure_ascii=False).encode()).hexdigest()
    old = conn.execute("SELECT content_hash FROM laws WHERE code=?", (law.code,)).fetchone()
    if old and old[0] == h:
        conn.execute("UPDATE laws SET checked_at=? WHERE code=?", (db.now(), law.code))
        return 0
    ids = [r[0] for r in conn.execute("SELECT id FROM law_articles WHERE law_code=?", (law.code,))]
    if ids:
        conn.executemany("DELETE FROM law_articles_fts WHERE rowid=?", [(i,) for i in ids])
        conn.execute("DELETE FROM law_articles WHERE law_code=?", (law.code,))
    conn.execute(
        """INSERT INTO laws(code,title,full_title,reg_id,uuid,url,content_hash,fetched_at,checked_at)
           VALUES(?,?,?,?,?,?,?,?,?)
           ON CONFLICT(code) DO UPDATE SET title=excluded.title, full_title=excluded.full_title,
             reg_id=excluded.reg_id, uuid=excluded.uuid, url=excluded.url,
             content_hash=excluded.content_hash, fetched_at=excluded.fetched_at,
             checked_at=excluded.checked_at""",
        (law.code, law.title, act["title"], act["id"], act["uuid"],
         f"{VIEWDOC_URL}?uuid={act['uuid']}&regactid={act['id']}&doctype=reg",
         h, db.now(), db.now()))
    for ord_, a in enumerate(arts):
        cur = conn.execute(
            """INSERT INTO law_articles(law_code,num,ord,heading,section,text)
               VALUES(?,?,?,?,?,?)""",
            (law.code, a["num"], ord_, a["heading"], a["section"], a["text"]))
        conn.execute("INSERT INTO law_articles_fts(rowid, body) VALUES(?,?)",
                     (cur.lastrowid, fold(f"{a['heading']}\n{a['text']}")))
    return len(arts)


def sync_laws(conn: sqlite3.Connection, codes: list[str] | None = None,
              client=None) -> dict[str, int | str]:
    from .http import Client

    own = client is None
    client = client or Client(delay=1.0)
    out: dict[str, int | str] = {}
    try:
        for code in codes or list(LAWS):
            law = LAWS[code]
            try:
                act, html = fetch_law(client, law)
                n = store_law(conn, law, act, html)
                conn.commit()
                out[code] = n
                log.info("%s: %s articles", code, n if n else "unchanged")
            except Exception as e:  # keep going; report per law
                conn.rollback()
                out[code] = f"error: {e}"
                log.warning("%s failed: %s", code, e)
    finally:
        if own:
            client.close()
    return out


# ---------------------------------------------------------------- lookup

def get_article(conn: sqlite3.Connection, law: str, num: str | int) -> dict | None:
    code = resolve_code(law)
    if code is None:
        return None
    n = fold(str(num)).strip().rstrip(".").replace(" ", "")
    n = re.sub(r"^(clan|cl)\.?", "", n)
    row = conn.execute(
        """SELECT a.*, l.full_title, l.url FROM law_articles a JOIN laws l ON l.code=a.law_code
           WHERE a.law_code=? AND fold(a.num)=?""", (code, n)).fetchone()
    return _row(row) if row else None


def _row(r: sqlite3.Row) -> dict:
    return {"law": r["law_code"], "law_title": LAWS[r["law_code"]].title,
            "article": r["num"], "heading": r["heading"], "section": r["section"],
            "text": r["text"], "source": r["full_title"], "url": r["url"]}


def search_law(conn: sqlite3.Connection, query: str, law: str | None = None,
               k: int = 10) -> list[dict]:
    from .search import query_terms

    terms = query_terms(query)
    if not terms:
        return []
    where, args = "", []
    if law:
        code = resolve_code(law)
        if code is None:
            return []
        where, args = "AND a.law_code=?", [code]
    rows = conn.execute(
        f"""SELECT a.*, l.full_title, l.url FROM law_articles_fts f
            JOIN law_articles a ON a.id=f.rowid JOIN laws l ON l.code=a.law_code
            WHERE law_articles_fts MATCH ? {where}
            ORDER BY bm25(law_articles_fts) LIMIT ?""",
        [" OR ".join(terms), *args, k]).fetchall()
    return [_row(r) for r in rows]


def parse_ref(ref: str) -> tuple[str, str] | None:
    """'ZPP:192' or 'ZPP 192' -> ('ZPP', '192')."""
    m = re.match(r"^\s*([^:\s]+)\s*[:\s]\s*(?:čl\.?|član)?\s*(\d+[a-zа-ш]?)\s*$", ref, re.I)
    return (m.group(1), m.group(2)) if m else None
