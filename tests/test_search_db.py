"""End-to-end tests against a small real database.

These cover the parts that only show up once data is in SQLite: the keyword hot
path without the documents join, the int8 vector sidecar, and the slim
`build-dist` copy (contentless FTS5 plus zlib-compressed text).
"""

from __future__ import annotations

import pytest

from vrhsudrs import db, dist, search
from vrhsudrs.chunk import index_pending
from vrhsudrs.db import now

DOCS = [
    # (url, case_no, date, text)
    ("https://x/1", "Рев 100/2024", "2024-03-01",
     "Тужилац је упао у необезбеђени шахт без поклопца на тротоару и задобио "
     "тешку телесну повреду. Одговорност постоји по члану 184. Закона о "
     "облигационим односима, као штета од опасне ствари."),
    ("https://x/2", "Рев 200/2024", "2024-04-01",
     "Ревизиони шахт је у дворишту зграде. Одржавање канализационе мреже до "
     "првог ревизионог шахта врши давалац услуга, а секундарну мрежу од "
     "ревизионог шахта надаље одржавају корисници услуга. Накнада штете због "
     "плављења подрума."),
    ("https://x/3", "Рев 300/2024", "2024-05-01",
     "Трошкови сахране као посебан вид накнаде материјалне штете у случају "
     "смрти, по члану 193. ЗОО, подразумевају уобичајене трошкове по месним "
     "обичајима."),
    ("https://x/4", "Рев 400/2024", "2024-06-01",
     "Отказ уговора о раду због злоупотребе боловања. Запослени је у току "
     "боловања радио код другог послодавца, што је отказни разлог."),
]


@pytest.fixture
def small_db(tmp_path, monkeypatch):
    monkeypatch.setattr(db.config, "DB_PATH", tmp_path / "t.db")
    conn = db.connect()
    for url, case_no, date, text in DOCS:
        conn.execute(
            """INSERT INTO documents(url, kind, case_no, case_key, court, matter,
                   decision_date, text, content_hash, status, fetched_at)
               VALUES(?,'decision',?,?,'sc','Грађанска',?,?,?,'ok',?)""",
            (url, case_no, case_no.lower(), date, text, str(hash(text)), now()))
    conn.commit()
    index_pending(conn)
    return conn


def ids(rows):
    return {r["case_no"] for r in rows}


# ------------------------------------------------------------------ keyword


def test_short_word_does_not_match_unrelated_stem(small_db):
    """'šaht' must not drag in 'sahrana' — the old sah* prefix did exactly that."""
    hits = search.search(small_db, "šaht", 10)
    assert ids(hits) == {"Рев 100/2024", "Рев 200/2024"}
    assert "Рев 300/2024" not in ids(hits)   # trošak sahrane


def test_cyrillic_and_latin_agree(small_db):
    assert ids(search.search(small_db, "шахт", 10)) == \
           ids(search.search(small_db, "saht", 10))


def test_quoted_phrase_is_exact(small_db):
    hits = search.search(small_db, '"revizioni šaht"', 10)
    assert ids(hits) == {"Рев 200/2024"}


def test_quoted_phrase_is_not_padded_with_semantic_neighbours(small_db):
    """A lexical question returns only what contains the wording."""
    assert len(search.search(small_db, '"revizioni šaht"', 10, mode="hybrid")) == 1


def test_conjunctive_first_prefers_documents_with_every_term(small_db):
    hits = search.search(small_db, "otkaz zbog zloupotrebe bolovanja", 10)
    assert hits[0]["case_no"] == "Рев 400/2024"


def test_filters_still_apply(small_db):
    assert search.search(small_db, "šaht", 10, court="us") == []
    assert ids(search.search(small_db, "šaht", 10, date_from="2024-04-01")) == \
           {"Рев 200/2024"}


def test_chunks_only_exist_for_ok_documents(small_db):
    """search.py drops the documents join on this invariant."""
    small_db.execute("UPDATE documents SET status='error' WHERE case_no='Рев 300/2024'")
    small_db.commit()
    index_pending(small_db)
    bad = small_db.execute(
        """SELECT count(*) FROM chunks c JOIN documents d ON d.id=c.document_id
           WHERE d.status!='ok'""").fetchone()[0]
    assert bad == 0


# --------------------------------------------------------------- build-dist


@pytest.fixture
def dist_db(small_db, tmp_path):
    small_db.commit()
    out = dist.build(src=tmp_path / "t.db", dst=tmp_path / "d.db")
    conn = db.connect(out, readonly=True)
    return conn


def test_dist_database_is_smaller(small_db, tmp_path):
    small_db.commit()
    src = tmp_path / "t.db"
    out = dist.build(src=src, dst=tmp_path / "d.db")
    assert out.stat().st_size < src.stat().st_size


def test_dist_fts_is_contentless(dist_db):
    sql = dist_db.execute(
        "SELECT sql FROM sqlite_master WHERE name='chunks_fts'").fetchone()[0]
    assert "content=''" in sql
    # Contentless FTS5 keeps the index but not the text: reading the column back
    # yields NULL, which is the ~719 MB that stops shipping.
    assert dist_db.execute("SELECT body FROM chunks_fts LIMIT 1").fetchone()[0] is None


def test_dist_drops_the_vector_table(dist_db):
    assert dist_db.execute(
        "SELECT 1 FROM sqlite_master WHERE name='chunks_vec'").fetchone() is None


def test_dist_text_is_compressed_but_readable(dist_db):
    row = dist_db.execute("SELECT * FROM documents LIMIT 1").fetchone()
    # chunks.text is NOT NULL, so build-dist blanks it instead of nulling.
    assert not row["text"] and row["textz"] is not None
    assert "члан" in db.row_text(row) or "шахт" in db.row_text(row)


def test_dist_search_still_works_with_snippets(dist_db):
    hits = search.search(dist_db, "šaht", 10)
    assert ids(hits) == {"Рев 100/2024", "Рев 200/2024"}
    assert all(h["snippet"] for h in hits)


def test_dist_phrase_search_still_works(dist_db):
    """Phrases need FTS5 detail=full, which contentless tables keep by default."""
    assert ids(search.search(dist_db, '"revizioni šaht"', 10)) == {"Рев 200/2024"}


# ------------------------------------------------------------- vectors.i8


@pytest.fixture
def vec_db(tmp_path, monkeypatch):
    """A chunks_vec table of random unit vectors, plus the int8 sidecar."""
    import numpy as np
    import sqlite_vec

    monkeypatch.setattr(db.config, "DB_PATH", tmp_path / "v.db")
    monkeypatch.setattr(db.config, "DATA_DIR", tmp_path)
    conn = db.connect()
    if not conn.vec_ok:
        pytest.skip("sqlite-vec not loadable")
    dim, n = 384, 3_000
    rng = np.random.default_rng(7)
    mat = rng.standard_normal((n, dim)).astype(np.float32)
    mat /= np.linalg.norm(mat, axis=1, keepdims=True)
    conn.execute(
        f"CREATE VIRTUAL TABLE chunks_vec USING vec0(embedding float[{dim}] "
        f"distance_metric=cosine)")
    for i, v in enumerate(mat, 1):
        conn.execute("INSERT INTO chunks_vec(rowid, embedding) VALUES(?,?)",
                     (i, sqlite_vec.serialize_float32(v.tolist())))
    conn.commit()
    return conn, mat, tmp_path


def test_build_vectors_writes_a_quarter_size_sidecar(vec_db):
    from vrhsudrs import vectors

    conn, mat, data_dir = vec_db
    n = vectors.build(conn, "test-model", data_dir=data_dir)
    vp, ip, _ = vectors.paths(data_dir)
    assert n == len(mat)
    assert vp.stat().st_size == mat.nbytes // 4          # int8 vs float32
    assert vectors.meta(data_dir)["model"] == "test-model"
    assert vectors.available("test-model", data_dir)
    assert not vectors.available("other-model", data_dir)


def test_int8_topk_agrees_with_exact_cosine(vec_db):
    import numpy as np

    from vrhsudrs import vectors

    conn, mat, data_dir = vec_db
    vectors.build(conn, "test-model", data_dir=data_dir)
    idx = vectors.Index(data_dir)

    rng = np.random.default_rng(11)
    recalls = []
    for _ in range(5):
        q = rng.standard_normal(mat.shape[1]).astype(np.float32)
        q /= np.linalg.norm(q)
        exact = set(np.argsort(-(mat @ q))[:50] + 1)       # rowids are 1-based
        got = {cid for cid, _ in idx.topk(q, 50)}
        recalls.append(len(exact & got) / 50)
    assert np.mean(recalls) >= 0.9, recalls


def test_int8_scores_track_cosine(vec_db):
    import numpy as np

    from vrhsudrs import vectors

    conn, mat, data_dir = vec_db
    vectors.build(conn, "test-model", data_dir=data_dir)
    idx = vectors.Index(data_dir)
    q = mat[0]
    top = idx.topk(q, 3)
    assert top[0][0] == 1                       # a vector is nearest to itself
    assert top[0][1] == pytest.approx(1.0, abs=0.02)
    assert top[0][1] > top[1][1] > top[2][1]


def test_topk_is_order_independent_of_thread_count(vec_db, monkeypatch):
    from vrhsudrs import vectors

    conn, mat, data_dir = vec_db
    vectors.build(conn, "test-model", data_dir=data_dir)
    q = mat[5]
    monkeypatch.setenv("VRHSUDRS_SEARCH_THREADS", "1")
    serial = vectors.Index(data_dir).topk(q, 20)
    monkeypatch.setenv("VRHSUDRS_SEARCH_THREADS", "8")
    threaded = vectors.Index(data_dir).topk(q, 20)
    assert [c for c, _ in serial] == [c for c, _ in threaded]


def test_filtered_vector_arm_uses_two_rowid_lookups(vec_db, monkeypatch):
    """Regression: one combined IN-list + join query cost 4.1 s instead of 0.1 s."""
    from vrhsudrs import search, vectors

    conn, mat, data_dir = vec_db
    vectors.build(conn, "test-model", data_dir=data_dir)
    monkeypatch.setattr(vectors, "_index", None)
    monkeypatch.setattr(vectors.config, "DATA_DIR", data_dir)

    # Two documents, one chunk each, pointing at vector rowids 1 and 2.
    for i, court in ((1, "sc"), (2, "us")):
        conn.execute(
            """INSERT INTO documents(id, url, kind, court, decision_date, text,
                                     status) VALUES(?,?,'decision',?,?,?,'ok')""",
            (i, f"https://y/{i}", court, f"2024-0{i}-01", "tekst"))
        conn.execute("INSERT INTO chunks(id, document_id, ord, text) VALUES(?,?,0,?)",
                     (i, i, "tekst"))
    conn.commit()

    # Ask for every vector, so which of the two chunks comes back is decided by
    # the filter and not by how near the random vectors happen to be.
    everything = len(mat)
    rows = search._vec_numpy(conn, mat[0], "", [], everything)
    assert {r["document_id"] for r in rows} == {1, 2}

    where, args = search._filters("sc", None, None, None, None, None)
    rows = search._vec_numpy(conn, mat[0], where, args, everything)
    assert {r["document_id"] for r in rows} == {1}

    where, args = search._filters(None, None, None, None, "2024-02-01", None)
    rows = search._vec_numpy(conn, mat[0], where, args, everything)
    assert {r["document_id"] for r in rows} == {2}


def test_indexing_never_uses_the_onnx_backend(tmp_path, monkeypatch):
    """Passage vectors must come from the same weights as the stored index.

    The ONNX encoder sits at cosine 0.9976 against torch, not 1.0, so it is a
    query-side backend only; embedding new passages with it would leave the
    index inconsistent with itself.
    """
    from vrhsudrs import embed

    monkeypatch.setattr(db.config, "DB_PATH", tmp_path / "e.db")
    conn = db.connect()
    if not conn.vec_ok:
        pytest.skip("sqlite-vec not loadable")
    conn.execute("CREATE VIRTUAL TABLE chunks_vec USING vec0(embedding float[4])")
    conn.execute("INSERT INTO documents(url, kind, status) VALUES('u','decision','ok')")
    for t in ("prvi chunk", "drugi chunk"):
        conn.execute("INSERT INTO chunks(document_id, ord, text) VALUES(1,0,?)", (t,))
    conn.commit()

    calls = []

    def fake_encode(texts, name, *, query, prefer_onnx=True):
        calls.append({"query": query, "prefer_onnx": prefer_onnx, "n": len(texts)})
        return [[0.1, 0.2, 0.3, 0.4] for _ in texts]

    monkeypatch.setattr(embed, "encode", fake_encode)
    monkeypatch.setattr(embed, "ensure_vec_table", lambda *a, **k: None)

    assert embed.embed_pending(conn, "test-model") == 2
    assert calls, "embed_pending did not encode anything"
    assert all(c["prefer_onnx"] is False for c in calls), calls
    assert all(c["query"] is False for c in calls), calls


def test_dist_database_refuses_reindexing(small_db, tmp_path):
    """A snapshot cannot be incrementally reindexed; say so, don't fail in FTS."""
    small_db.commit()
    out = dist.build(src=tmp_path / "t.db", dst=tmp_path / "d.db")
    conn = db.connect(out)
    with pytest.raises(RuntimeError, match="distribution database"):
        index_pending(conn)
