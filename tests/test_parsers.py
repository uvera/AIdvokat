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
    assert t == ["otka*", "ugovo*", "rad*"]
