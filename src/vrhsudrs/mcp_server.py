"""MCP server exposing the case-law database to any MCP client
(Claude Code / Desktop, Cursor, ChatGPT connectors)."""

from __future__ import annotations

import sqlite3
import threading
from typing import Literal

from mcp.server.fastmcp import FastMCP

from . import db, laws as L, search as S, templates as T
from .listing import COURTS, MATTERS

INSTRUCTIONS = """\
База судске праксе Врховног суда Србије (vrh.sud.rs): одлуке Врховног суда (sc),
Врховног касационог суда (vks) и Врховног суда Србије (vs), билтени, правна схватања,
изабране сентенце и материјали о уједначавању праксе, као и одлуке Уставног суда
(court="us", ustavni.sud.rs).
- Претрага ради и на латиници и на ћирилици, без обзира на дијакритике.
- Увек цитирај број предмета, суд, датум и URL извора из резултата.
- За пун текст одлуке позови get_document са id из резултата претраге.

Закони и састављање поднесака:
- База садржи пречишћене текстове закона са pravno-informacioni-sistem.rs (ЗПП, ЗОО, ЗКП, КЗ,
  ЗИО, ЗВП, Породични закон, Закон о раду...). Члан закона цитирај САМО онако како га врати
  get_law_article или search_law; никад не измишљај број или текст члана.
- За тужбу, жалбу, ревизију, кривичну пријаву и сл.: list_templates -> get_template ->
  search_case_law (2-3 релевантне одлуке) -> попуни шаблон чињеницама корисника.
- Пиши у духу адвоката: get_template враћа правила стила (stil), а get_drafting_guide цело
  упутство (петитум, камата, трошкови, где сме пракса, провера пре предаје). Обавезно их примени.
- Ако недостају обавезни подаци (поља шаблона), питај корисника или их остави као {{ПОЉЕ}}.
- Текст закона још помиње „Врховни касациони суд"; од 2024. то је Врховни суд.
- Сваки нацрт заврши напоменом да је аутоматски састављен и да га мора проверити адвокат."""

mcp = FastMCP("vrhsudrs", instructions=INSTRUCTIONS)

_local = threading.local()


def conn() -> sqlite3.Connection:
    """One read-only connection per thread.

    FastMCP runs sync tool functions via anyio.to_thread, so a single shared
    sqlite3.Connection was being used from several threads. Read-only
    connections are cheap and take no locks, so a connection per thread avoids
    both the crash and any contention.
    """
    c = getattr(_local, "conn", None)
    if c is None:
        c = _local.conn = db.connect(readonly=True)
    return c


Kind = Literal["decision", "bulletin", "legal_position", "sentence", "harmonization",
               "referat", "comparative"]


@mcp.tool()
def search_case_law(
    query: str,
    court: Literal["sc", "vks", "vs", "us"] | None = None,
    matter: str | None = None,
    registrant: str | None = None,
    kind: Kind | None = None,
    date_from: str | None = None,
    date_to: str | None = None,
    k: int = 10,
    mode: Literal["hybrid", "keyword", "semantic"] = "hybrid",
) -> list[dict]:
    """Search Serbian Supreme Court and Constitutional Court case law.

    Args:
        query: natural-language or keyword query, Latin or Cyrillic
            (e.g. "otkaz ugovora o radu zbog tehnološkog viška").
        court: sc = Врховни суд (2024–), vks = Врховни касациони суд (2010–2023),
            vs = Врховни суд Србије (–2009), us = Уставни суд (уставне жалбе Уж,
            оцена уставности IУз...; ustavni.sud.rs).
        matter: Грађанска / Кривична / Управна / "Заштита права на суђење у разумном року"
            (Latin OK: "gradjanska", "krivicna").
        registrant: case register, e.g. "Рев", "Рев2", "Прев", "Кзз", "Уж" (Latin OK).
        kind: limit to a document type; decisions are the bulk.
        date_from / date_to: ISO dates (YYYY-MM-DD) on the decision date.
        k: number of documents to return (max 50).
        mode: hybrid (default), keyword (BM25 only), semantic (vectors only).
    """
    return S.search(conn(), query, min(max(k, 1), 50), court=court, matter=matter,
                    registrant=registrant, kind=kind, date_from=date_from, date_to=date_to,
                    mode=mode)


@mcp.tool()
def get_document(id: int | None = None, case_no: str | None = None,
                 max_chars: int = 60000) -> dict:
    """Full text and metadata of one document.

    Args:
        id: document id from search_case_law results (preferred).
        case_no: case number such as "Рев2 3992/2023" or "Rev2 3992/2023".
        max_chars: truncate very long texts (bulletins can be hundreds of pages).
    """
    d = S.get_document(conn(), id=id, case_no=case_no)
    if d is None:
        return {"error": "not found"}
    text = db.row_text(d)
    return {
        "id": d["id"], "kind": d["kind"], "title": d["title"], "case_no": d["case_no"],
        "court": COURTS.get(d["court"] or ""), "matter": d["matter"],
        "registrant": d["registrant"], "decision_date": d["decision_date"],
        "descriptors": d["descriptors"], "section": d["section_path"], "url": d["url"],
        "status": d["status"], "chars": len(text),
        "truncated": len(text) > max_chars, "text": text[:max_chars],
    }


@mcp.tool()
def list_filters() -> dict:
    """Allowed filter values and the registrants actually present in the database."""
    regs = [r[0] for r in conn().execute(
        """SELECT registrant FROM documents WHERE registrant IS NOT NULL
           GROUP BY registrant ORDER BY count(*) DESC""")]
    return {"courts": COURTS, "matters": list(MATTERS.values()), "registrants": regs,
            "kinds": list(Kind.__args__)}


@mcp.tool()
def get_stats() -> dict:
    """Database coverage: counts per kind/court, newest decision dates, last sync time."""
    c = conn()
    by_kind = {r[0]: r[1] for r in c.execute(
        "SELECT kind, count(*) FROM documents WHERE status='ok' GROUP BY kind")}
    by_court = {r[0]: {"count": r[1], "newest": r[2], "oldest": r[3]} for r in c.execute(
        """SELECT court, count(*), max(decision_date), min(decision_date) FROM documents
           WHERE kind='decision' AND status='ok' GROUP BY court""")}
    last = c.execute("SELECT mode, finished_at FROM runs ORDER BY id DESC LIMIT 1").fetchone()
    pending = c.execute("SELECT count(*) FROM documents WHERE status='pending'").fetchone()[0]
    return {"documents_by_kind": by_kind, "decisions_by_court": by_court,
            "pending_fetch": pending,
            "last_run": dict(last) if last else None,
            "embed_model": db.get_state(c, "embed_model"),
            "laws": {r[0]: {"articles": r[1], "fetched_at": r[2]} for r in c.execute(
                """SELECT l.code, count(a.id), l.fetched_at FROM laws l
                   LEFT JOIN law_articles a ON a.law_code=l.code GROUP BY l.code""")}}


@mcp.tool()
def list_templates(oblast: Literal["parnica", "krivica"] | None = None) -> list[dict]:
    """Drafting templates for court submissions (tužba, odgovor na tužbu, žalba, revizija,
    privremena mera, krivična prijava, privatna tužba, zahtev za zaštitu zakonitosti).

    Args:
        oblast: parnica (civil) or krivica (criminal); omit for all.
    """
    return T.list_templates(oblast)


@mcp.tool()
def get_template(id: str) -> dict:
    """One drafting template: skeleton body with {{PLACEHOLDERS}}, required fields (polja),
    deadlines (rokovi), practical notes (napomene), and the full text of the law articles it
    relies on (clanovi). Also a suggested case-law query (pretraga_prakse) for search_case_law,
    and the drafting style rules for this type (stil) — follow them: they make the draft read
    like an attorney's, not a layman's.

    Args:
        id: template id from list_templates, e.g. "tuzba-naknada-stete".
    """
    t = T.get_template(conn(), id)
    if t is None:
        return {"error": f"unknown template {id!r}", "available": [x["id"] for x in T.list_templates()]}
    return t


@mcp.tool()
def get_drafting_guide(section: str | None = None) -> dict:
    """Style rules for writing Serbian court submissions the way an attorney (advokat) does:
    tone, header (rubrum), facts with evidence, how the petitum must be worded
    ("USVAJA SE ... u celosti, pa se OBAVEZUJE ..."), interest and costs, when case law may be
    cited, grounds in appeals, and a pre-submission checklist. get_template already includes
    the relevant part; use this for the full guide or another section.

    Args:
        section: e.g. "opste", "tuzba", "revizija", "krivicna-prijava", "provera"; omit for all.
    """
    st = {k: v for k, v in T.load_style().items() if not k.startswith("_")}
    if section is None:
        return st
    name = T.style_section(section)
    if name is None:
        return {"error": f"unknown section {section!r}", "sections": list(st)}
    return {name: st[name]}


@mcp.tool()
def get_law_article(law: str, article: str) -> dict:
    """Exact current text of one article of a Serbian law (consolidated text from the official
    Legal Information System, pravno-informacioni-sistem.rs).

    Args:
        law: code or name, e.g. "ZPP", "ZOO", "ZKP", "KZ", "ZIO", "ZVP", "PZ", "ZR",
            or "Zakon o parničnom postupku" (Latin or Cyrillic).
        article: article number, e.g. "192", "433a", "čl. 200".
    """
    a = L.get_article(conn(), law, article)
    if a is None:
        code = L.resolve_code(law)
        return {"error": "not found", "law_known": code is not None,
                "laws": {c: l.title for c, l in L.LAWS.items()}}
    return a


@mcp.tool()
def search_law(query: str, law: str | None = None, k: int = 10) -> list[dict]:
    """Keyword search over law articles (Latin or Cyrillic).

    Args:
        query: e.g. "rok za žalbu na presudu", "naknada nematerijalne štete".
        law: limit to one law code (ZPP, ZOO, ZKP, KZ...).
        k: max results (max 30).
    """
    return L.search_law(conn(), query, law, min(max(k, 1), 30))


@mcp.prompt()
def sastavi_podnesak(tip: str, cinjenice: str) -> str:
    """Sastavi nacrt podneska (tužba, žalba, krivična prijava...) iz šablona, zakona i prakse."""
    return f"""Sastavi nacrt podneska tipa: {tip}

Činjenice koje je dao korisnik:
{cinjenice}

Postupak:
1. Pozovi list_templates i izaberi šablon koji odgovara tipu podneska.
2. Pozovi get_template: koristi strukturu tela, obavezna polja (polja), rokove, napomene i
   pravila stila (stil). Piši kao advokat, ne kao stranka — stil je obavezujući.
3. Članove zakona citiraj samo iz polja 'clanovi' ili preko get_law_article / search_law.
4. Pozovi search_case_law sa 'pretraga_prakse' iz šablona dopunjenim činjenicama; izaberi 2-3
   najrelevantnije odluke. Gde praksa sme u tekst podneska, a gde ide samo u napomenu, piše u stilu.
5. Popuni šablon ODELJAK PO ODELJAK: svaki naslov i podnaslov šablona mora postojati u nacrtu,
   nijedan ne preskači i ne sažimaj. Tekst u {{...}} je uputstvo šta da napišeš — zameni ga
   punim pasusima. Obrazloženje zahteva piši po šemi A-B-V-G (pravilo, činjenice, dokaz,
   zaključak), pravnog leka po šemi P-N-Z-U (pobijano, nepravilnost, zaključak, uticaj).
   Podatke koji nedostaju ostavi kao [POLJE] i nabroj ih u napomeni.
6. Prođi listu 'provera' iz stila stavku po stavku i dopiši sve što fali pre nego što predaš.
7. Ispod nacrta, odvojeno: Napomena za korisnika (podaci koji fale, rokovi, korišćena praksa) i
   rečenica "Nacrt je automatski sastavljen i mora ga proveriti advokat pre podnošenja."
"""


def _warm() -> None:
    """Pay the encoder load and the first page faults before a user waits on them."""
    from . import config, embed, vectors
    from .db import get_state

    try:
        c = conn()
        model = get_state(c, "embed_model") or config.EMBED_MODEL
        if embed.available(model):
            embed.warm(model)
        if vectors.available(model):
            vectors.index()
        search_case_law("naknada štete", k=1, mode="keyword")
    except Exception:  # noqa: BLE001 — never let warm-up stop the server
        pass


def run(http: str | None = None) -> None:
    threading.Thread(target=_warm, name="vrhsudrs-warm", daemon=True).start()
    if http:
        host, _, port = http.rpartition(":")
        mcp.settings.host = host or "127.0.0.1"
        mcp.settings.port = int(port)
        mcp.run(transport="streamable-http")
    else:
        mcp.run()
