import re
from pathlib import Path

from vrhsudrs.chunk import chunk_text
from vrhsudrs.decision import parse_page
from vrhsudrs.listing import parse_listing, parse_summary, split_title
from vrhsudrs.normalize import fold, html_to_text, parse_date, to_latin
from vrhsudrs.search import query_terms
from vrhsudrs.sections import parse_section_page

FX = Path(__file__).parent / "fixtures"


def read(name: str) -> str:
    return (FX / name).read_text(encoding="utf-8")


def test_translit_and_fold():
    assert to_latin("Љубљана Џеп Ђорђе") == "Ljubljana Džep Đorđe"
    assert fold("Грађанска материја") == "gradjanska materija"
    assert fold("Građanska") == fold("Грађанска")


def test_parse_date():
    assert parse_date("Датум: 28.10.2026.") == "2026-10-28"
    assert parse_date("nema") is None


def test_split_title():
    assert split_title("Рев2 3992/2023 3.19.1.26.1.4") == ("Рев2 3992/2023", "3.19.1.26.1.4")
    assert split_title("Прев 731/2024 3.2.1.7; 3.2.1.6")[1] == "3.2.1.7; 3.2.1.6"


def test_parse_summary():
    m = parse_summary("Грађанска материја / Уписници: Рев2 / Бр. предмета: 3992/2023 / Датум: 28.10.2026.")
    assert m == {"matter": "Грађанска", "registrant": "Рев2", "number": "3992/2023",
                 "decision_date": "2026-10-28"}


def test_parse_listing():
    items = parse_listing(read("listing.html"), "sc")
    assert len(items) == 10
    it = items[0]
    assert it["url"].startswith("https://www.vrh.sud.rs/sr/")
    assert "%" not in it["url"]
    assert it["case_no"] and it["registrant"] and it["decision_date"]
    assert it["court"] == "sc"


def test_parse_decision():
    p = parse_page(read("decision.html"))
    assert p["nid"] == 109621
    assert p["title"].startswith("Рев2 3992/2023")
    assert "Р Е Ш Е Њ Е" in p["text"]
    assert "<" not in p["text"]
    assert p["pdf_url"].endswith("/109621")


def test_section_index_page():
    info = parse_section_page(read("section_index.html"), "https://www.vrh.sud.rs/sr/x")
    assert any(u.endswith("/sr/2025") for u in info.pages)
    assert any(u.lower().endswith(".pdf") for u, _ in info.files)
    # sidebar menu must not leak in
    assert not any("билтен" in u for u in info.pages)


def test_section_year_page():
    info = parse_section_page(read("section_year.html"), "https://www.vrh.sud.rs/sr/2025")
    assert len(info.files) >= 5


def test_html_to_text():
    assert html_to_text("<p>a<br/>b</p><p>c&nbsp;d</p>") == "a\nb\n\nc d"


def test_chunking_overlap_and_size():
    text = "\n\n".join(f"Параграф {i} " + "реч " * 100 for i in range(30))
    chunks = chunk_text(text, max_chars=2000, overlap=600)
    assert len(chunks) > 5
    assert all(len(c) <= 2600 for c in chunks)
    assert chunks[1].split("\n\n")[0] in chunks[0]  # overlap carried


def test_query_terms():
    t = query_terms("Otkaz ugovora o radu")
    assert t == ["otka*", "ugovo*", "radu*"]


def test_query_terms_never_stems_below_four_chars():
    # 'saht' used to become 'sah*', which matched sahrana and šahisti; 'radu'
    # became 'rad*', which matched 239k of 492k chunks.
    assert query_terms("šaht") == ["saht*"]
    assert query_terms("рев") == ["rev"]        # 3 chars: kept whole, no prefix
    assert query_terms("revizioni") == ["revizio*"]
    assert all(len(t.rstrip("*")) >= 4 for t in query_terms("upad u šaht naknada štete"))


def test_query_terms_drops_noise_words():
    assert "zbog" not in " ".join(query_terms("otkaz zbog bolovanja"))
    assert query_terms("otkaz zbog bolovanja") == ["otka*", "bolovan*"]


def test_parse_query_keeps_quoted_phrases():
    from vrhsudrs.search import match_exprs, parse_query

    phrases, terms = parse_query('"revizioni šaht"')
    assert phrases == ["revizioni saht"]
    assert terms == []
    assert match_exprs(phrases, terms) == ['"revizioni saht"']

    phrases, terms = parse_query('"revizioni šaht" naknada štete')
    assert phrases == ["revizioni saht"]
    assert terms == ["nakna*", "stet*"]
    assert match_exprs(phrases, terms) == ['"revizioni saht"', "nakna*", "stet*"]


def test_parse_query_cyrillic_phrase_folds_to_latin():
    from vrhsudrs.search import parse_query

    assert parse_query('"ревизиони шахт"')[0] == ["revizioni saht"]


# ------------------------------------------------------------ laws + templates

def test_parse_articles_modern_markup():
    from vrhsudrs.laws import parse_articles

    arts = parse_articles(read("law_zkp.html"))
    assert [a["num"] for a in arts] == ["1", "2", "3"]
    a1 = arts[0]
    assert a1["heading"] == "Предмет законика"
    assert a1["section"].startswith("Глава I")
    assert a1["text"].startswith("Овај законик утврђује")
    assert "Значење израза" not in a1["text"]  # next article's heading is not body


def test_parse_articles_old_word_markup():
    from vrhsudrs.laws import parse_articles

    arts = {a["num"]: a for a in parse_articles(read("law_zoo.html"))}
    assert "154" in arts and "155" in arts
    assert arts["154"]["heading"] == "Основи одговорности"
    assert arts["154"]["text"].startswith("(1) Ко другоме проузрокује штету")
    assert "*" not in arts["155"]["text"]


def test_parse_articles_deleted_and_mixed_script():
    from vrhsudrs.laws import parse_articles

    html = """<p class="clan">Члан 1.</p><p>Текст.</p>
    <p class="hide-change">*Службени гласник РС, број 1/2020</p>
    <p class="hide-change">Члан 2.</p><p class="hide-change">Брисан је (види члан 3. Закона - 1/2020)</p>
    <p>Чл. 3–4.</p><p>Брисани су (види члан 5. Закона)</p>
    <p class="bold">Наслов</p><p>Члaн 5.</p><p>Латинично „a“ у ознаци.</p>
    <p>Члан 5а</p><p>Нови члан.</p>
    <p>ОДРЕДБЕ КОЈЕ НИСУ УНЕТЕ У ПРЕЧИШЋЕН ТЕКСТ</p><p>Члан 6.</p><p>Измена.</p>"""
    arts = {a["num"]: a for a in parse_articles(html)}
    assert list(arts) == ["1", "2", "3", "4", "5", "5а"]
    assert arts["2"]["text"].startswith("Брисан је")
    assert arts["4"]["text"].startswith("Брисани су")
    assert arts["5"]["heading"] == "Наслов"


def test_resolve_and_ref():
    from vrhsudrs.laws import parse_ref, resolve_code

    assert resolve_code("zpp") == "ZPP"
    assert resolve_code("Закон о парничном поступку") == "ZPP"
    assert resolve_code("zakonik o krivičnom postupku") == "ZKP"
    assert resolve_code("nepostojeći") is None
    assert parse_ref("ZPP:192") == ("ZPP", "192")
    assert parse_ref("ZKP 433a") == ("ZKP", "433a")


def test_law_store_and_lookup(tmp_path):
    from vrhsudrs import db, laws as L

    conn = db.connect(tmp_path / "t.db", vec=False)
    act = {"id": "1", "uuid": "u", "title": "Законик о кривичном поступку: 72/2011"}
    assert L.store_law(conn, L.LAWS["ZKP"], act, read("law_zkp.html")) == 3
    assert L.store_law(conn, L.LAWS["ZKP"], act, read("law_zkp.html")) == 0  # unchanged
    a = L.get_article(conn, "zkp", "čl. 2")
    assert a["heading"] == "Значење израза" and a["law"] == "ZKP"
    hits = L.search_law(conn, "osumnjičeni okrivljeni značenje", "ZKP")
    assert hits and hits[0]["article"] == "2"


def test_templates_valid():
    from vrhsudrs.laws import LAWS, parse_ref, resolve_code
    from vrhsudrs.templates import load_templates

    ts = load_templates()
    assert len(ts) >= 10
    assert {t["oblast"] for t in ts.values()} == {"parnica", "krivica"}
    for t in ts.values():
        assert "{{" in t["body"], t["id"]
        assert t["rokovi"] and t["napomene"], t["id"]
        for ref in t["pravni_osnov"]:
            law, _ = parse_ref(ref)
            assert resolve_code(law) in LAWS, (t["id"], ref)
        for f in t["polja"]:
            assert {"ime", "opis", "obavezno"} <= set(f), (t["id"], f)


def test_style_guide():
    from vrhsudrs.templates import get_template, load_style, load_templates, style_section

    st = load_style()
    assert {"opste", "tuzba", "provera"} <= set(st)
    for tid in load_templates():
        assert style_section(tid), f"no style section for {tid}"
        stil = get_template(None, tid, with_laws=False)["stil"]
        assert stil.startswith("## opste") and "## provera" in stil
    for tid in ("tuzba-opsta", "tuzba-naknada-stete"):
        body = load_templates()[tid]["body"]
        assert "**USVAJA SE** tužbeni zahtev" in body and "u celosti, pa se **OBAVEZUJE**" in body
    for t in load_templates().values():
        assert not re.search(r"\b(Tražim|Predlažem|molim)\b", t["body"]), t["id"]


def test_style_guide_articles_exist():
    """Every 'ZPP čl. 192'-style reference in _stil.md names a known law (and, when the real
    DB has laws synced, an existing article)."""
    import sqlite3

    from vrhsudrs import config
    from vrhsudrs.laws import LAWS
    from vrhsudrs.templates import STYLE_FILE

    refs = set(re.findall(r"\b(ZPP|ZOO|ZKP|KZ|ZIO) čl\. (\d+[a-z]?)", STYLE_FILE.read_text()))
    assert len(refs) > 15
    assert {law for law, _ in refs} <= set(LAWS)
    dbp = config.DATA_DIR / "vrhsudrs.db"
    if not dbp.exists():
        return
    conn = sqlite3.connect(f"file:{dbp}?mode=ro", uri=True, timeout=30)
    try:
        have = {(l, n) for l, n in conn.execute("SELECT law_code, num FROM law_articles")}
    except sqlite3.OperationalError:
        return
    if have:
        assert refs <= have, sorted(refs - have)


# ------------------------------------------------------------ Ustavni sud

def test_ustavni_listing():
    from vrhsudrs.ustavni import parse_listing, parse_total

    html = read("ustavni_listing.html")
    assert parse_total(html) and parse_total(html) > 20000
    items = parse_listing(html)
    assert len(items) == 10
    it = items[0]
    assert it["court"] == "us" and it["case_no"].startswith("Уж-")
    assert it["registrant"] == "Уж"
    assert it["url"].endswith(f"PredmetId={it['nid']}")
    assert it["decision_date"] and it["matter"]
    assert "Устав: Члан" in it["descriptors"]


def test_ustavni_document():
    from vrhsudrs.ustavni import parse_document

    text = parse_document(read("ustavni_document.html"))
    assert "О Д Л У К У" in text
    assert "уставна жалба" in text
    assert "<" not in text and len(text) > 5000


def test_ustavni_store_and_index(tmp_path):
    from vrhsudrs import db, search as S
    from vrhsudrs.chunk import index_pending
    from vrhsudrs.ustavni import parse_document, parse_listing, upsert

    conn = db.connect(tmp_path / "t.db", vec=False)
    it = parse_listing(read("ustavni_listing.html"))[0]
    assert upsert(conn, it, "2026-01-01") is True
    assert upsert(conn, it, "2026-01-02") is False
    text = parse_document(read("ustavni_document.html"))
    conn.execute("UPDATE documents SET text=?, content_hash='h', status='ok'", (text,))
    assert index_pending(conn) == 1
    hits = S.search(conn, "suđenje u razumnom roku ustavna žalba", 5, court="us", mode="keyword")
    assert hits and hits[0]["court"] == "Уставни суд"


def test_portal_listing():
    from vrhsudrs import portal

    html = read("portal_listing.html")
    assert portal.parse_total(html) == 76209
    assert not portal.is_captcha_page(html)
    items = portal.parse_listing(html, "sudska-praksa")
    assert len(items) == 3
    it = items[1]
    assert it["url"] == "https://sudskapraksa.sud.rs/sudska-praksa/648251"
    assert it["kind"] == "decision" and it["court"] == "portal"
    assert it["case_no"] == "Кд 55/2026" and it["registrant"] == "Кд"
    assert it["decision_date"] == "2026-02-10"
    assert it["section_path"].startswith("Врховни суд / Кривична материја")
    assert it["title"] == "Решење Кд 55/2026 од 10. 02. 2026."
    assert portal.file_url("sentence", 1) == "https://sudskapraksa.sud.rs/sentence/download/id/1/file/sentenca"


def test_portal_captcha_and_odt():
    import io
    import zipfile

    from vrhsudrs import portal

    assert portal.is_captcha_page('<form class="form-search-recaptcha-via-post">')
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as z:
        z.writestr("content.xml", '<office:document-content><office:body><text:p>Гж 1/2024'
                   '</text:p><text:p>У ИМЕ<text:s text:c="2"/>НАРОДА</text:p></office:body>'
                   '</office:document-content>')
    assert portal.file_to_text(buf.getvalue()) == "Гж 1/2024\nУ ИМЕ НАРОДА"


def test_portal_doc_year():
    from vrhsudrs.portal import doc_year

    assert doc_year("Број билтена: 2-3/2018") == "2018"
    assert doc_year("Билтен Врховног касационог суда број 2019-1") == "2019"
    assert doc_year("Bilten sudske prakse privrednih sudova 1/2017") == "2017"
    assert doc_year(None) is None


def test_portal_drop_duplicates(tmp_path):
    from vrhsudrs import db, portal

    conn = db.connect(tmp_path / "t.db", vec=False)
    for url, kind, nid, path in [
            ("https://sudskapraksa.sud.rs/sudska-praksa/1", "decision", 1, "Апелациони суд у Нишу"),
            ("https://sudskapraksa.sud.rs/sentence/1", "sentence", 1, "Апелациони суд у Нишу"),
            ("https://sudskapraksa.sud.rs/sentence/2", "sentence", 2, "Апелациони суд у Нишу"),
            ("https://sudskapraksa.sud.rs/sudska-praksa/3", "decision", 3, "Врховни суд / x")]:
        conn.execute("INSERT INTO documents(url, kind, nid, court, section_path) VALUES(?,?,?,?,?)",
                     (url, kind, nid, "portal", path))
    portal.drop_duplicates(conn)
    st = dict(conn.execute("SELECT url, status FROM documents").fetchall())
    assert st["https://sudskapraksa.sud.rs/sentence/1"] == "removed"
    assert st["https://sudskapraksa.sud.rs/sentence/2"] == "pending"
    assert st["https://sudskapraksa.sud.rs/sudska-praksa/1"] == "pending"
    assert st["https://sudskapraksa.sud.rs/sudska-praksa/3"] == "removed"
