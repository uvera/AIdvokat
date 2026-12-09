"""Command-line entry point: `vrhsudrs --help`."""

from __future__ import annotations

import json
import logging
from pathlib import Path
from typing import Optional

import typer

from . import config, db
from .db import now

app = typer.Typer(add_completion=False, no_args_is_help=True,
                  help="Scraper + RAG baza sudske prakse Vrhovnog suda Srbije.")

ALL_COURTS = ["sc", "vks", "vs"]


@app.callback()
def _main(verbose: bool = typer.Option(False, "-v", "--verbose")) -> None:
    logging.basicConfig(
        level=logging.DEBUG if verbose else logging.INFO,
        format="%(asctime)s %(levelname)s %(name)s: %(message)s",
    )
    for name in ("httpx", "httpx2", "huggingface_hub", "sentence_transformers"):
        logging.getLogger(name).setLevel(logging.WARNING)


def _courts(court: Optional[list[str]]) -> list[str]:
    cs = court or ALL_COURTS
    bad = [c for c in cs if c not in ALL_COURTS]
    if bad:
        raise typer.BadParameter(f"unknown court(s) {bad}; use sc, vks, vs")
    return cs


def _index(conn, embed: bool) -> None:
    from .chunk import index_pending

    n = index_pending(conn)
    typer.echo(f"chunked {n} documents")
    if embed:
        from . import embed as E

        if E.available():
            typer.echo(f"embedded {E.embed_pending(conn)} chunks ({config.EMBED_MODEL})")
        else:
            typer.echo("embeddings skipped: install with  pip install -e '.[embed]'")


@app.command()
def backfill(
    court: Optional[list[str]] = typer.Option(None, "--court", "-c", help="sc, vks, vs (repeatable)"),
    limit: Optional[int] = typer.Option(None, help="max decisions to fetch this run"),
    skip_listing: bool = typer.Option(False, help="only drain the fetch queue"),
    since: Optional[str] = typer.Option(None, help="ISO date; keep only decisions from this date on "
                                        "(saved: later syncs respect it). 'all' clears it."),
    years: Optional[int] = typer.Option(None, help="shortcut for --since <today - N years>"),
    index: bool = typer.Option(True, help="chunk/embed after fetching"),
    embed: bool = typer.Option(True),
) -> None:
    """Full initial load. Resumable: interrupt anytime, rerun to continue."""
    from .http import Client
    from .sync import Stats, fetch_decisions, record_run, sync_listing

    from datetime import date

    cs = _courts(court)
    conn, client, st, started = db.connect(), Client(), Stats(), now()
    if years:
        t = date.today()
        since = t.replace(year=t.year - years).isoformat()
    if since == "all":
        conn.execute("DELETE FROM state WHERE key='horizon'")
    elif since:
        date.fromisoformat(since)
        db.set_state(conn, "horizon", since)
    conn.commit()
    if h := db.get_state(conn, "horizon"):
        typer.echo(f"horizon: decisions from {h}")
    try:
        if not skip_listing:
            st += sync_listing(client, conn, cs, full=True)
        st += fetch_decisions(client, conn, limit, cs)
    finally:
        record_run(conn, "backfill", started, st)
        client.close()
    typer.echo(json.dumps(st.__dict__))
    if index:
        _index(conn, embed)


@app.command()
def sync(
    court: Optional[list[str]] = typer.Option(None, "--court", "-c"),
    full_listing: bool = typer.Option(False, help="re-list everything (catch late publications/removals)"),
    sections: bool = typer.Option(False, help="also crawl bulletins/legal positions/sentences"),
    sections_only: bool = typer.Option(False),
    limit: Optional[int] = typer.Option(None, help="max decisions to fetch this run"),
    index: bool = typer.Option(True),
    embed: bool = typer.Option(True),
) -> None:
    """Periodic update from the reference date (newest known decision − lookback)."""
    from .http import Client
    from .sync import Stats, crawl_sections, fetch_decisions, record_run, refresh_pdfs, sync_listing

    cs = _courts(court)
    conn, client, st, started = db.connect(), Client(), Stats(), now()
    mode = "sections" if sections_only else ("sync-full" if full_listing else "sync")
    try:
        if not sections_only:
            st += sync_listing(client, conn, cs, full=full_listing)
            st += fetch_decisions(client, conn, limit, cs)
        if sections or sections_only:
            st += crawl_sections(client, conn)
            st += refresh_pdfs(client, conn, check_changes=True)
    finally:
        record_run(conn, mode, started, st)
        client.close()
    typer.echo(json.dumps(st.__dict__))
    if index:
        _index(conn, embed)


@app.command()
def prefetch(
    keywords: str = typer.Argument(..., help="Cyrillic works best, e.g. 'несавестан држалац одржај'"),
    court: Optional[list[str]] = typer.Option(None, "--court", "-c"),
    max_per_court: int = typer.Option(100, help="top-N by the site's relevance ranking"),
    index: bool = typer.Option(True),
    embed: bool = typer.Option(True),
) -> None:
    """Fetch decisions on one topic now (via the site's search), ahead of the full backfill."""
    from .http import Client
    from .sync import Stats, prefetch_keywords, record_run

    cs = _courts(court)
    conn, client, st, started = db.connect(), Client(), Stats(), now()
    try:
        st += prefetch_keywords(client, conn, keywords, cs, max_per_court)
    finally:
        record_run(conn, "prefetch", started, st, note=keywords)
        client.close()
    typer.echo(json.dumps(st.__dict__))
    if index:
        _index(conn, embed)


@app.command("eval")
def eval_cmd(
    file: Optional[Path] = typer.Option(None, help="reference queries JSON (default evals/reference_queries.json)"),
    k: int = typer.Option(10, "-k", "--k"),
    prefetch_first: bool = typer.Option(False, "--prefetch", help="first fetch each query's 'prefetch' topic"),
    max_per_court: int = typer.Option(50),
    repeats: int = typer.Option(3, help="searches per query/mode; fastest is reported"),
    as_json: bool = typer.Option(False, "--json"),
) -> None:
    """Score and time retrieval on the reference queries (p@k, recall@k, p50/p95 latency)."""
    from . import evaluate as E

    queries = E.load(file) if file else E.load()
    conn = db.connect()
    if prefetch_first:
        from .http import Client
        from .chunk import index_pending
        from .sync import prefetch_keywords

        client = Client()
        for q in queries:
            if q.get("prefetch"):
                typer.echo(f"prefetch: {q['prefetch']}")
                prefetch_keywords(client, conn, q["prefetch"], ALL_COURTS, max_per_court)
        client.close()
        _index(conn, True)
    rep = E.run(conn, queries, k, repeats=repeats)
    summary = E.summarize(rep)
    if as_json:
        typer.echo(json.dumps({"queries": rep, "summary": summary},
                              ensure_ascii=False, indent=2))
        return
    for r in rep:
        typer.echo(f"\n{r['id']}  ({r['relevant_in_db']} relevant docs in DB)\n  q: {r['query']}")
        for mode in ("hybrid", "keyword", "semantic"):
            m = r[mode]
            typer.echo(f"  {mode:8} p@{k}={m['p@k']:<4} recall@{k}={str(m['recall@k']):<5} "
                       f"{m['ms']:>8.1f} ms  first_hit={m['first_hit_rank']}  top={m['top']}")
    typer.echo("\nsummary")
    for mode, s in summary.items():
        typer.echo(f"  {mode:8} p@{k}={s['p@k']:<6} recall@{k}={str(s['recall@k']):<6} "
                   f"p50={s['ms_p50']:>8.1f} ms  p95={s['ms_p95']:>8.1f} ms  "
                   f"max={s['ms_max']:>8.1f} ms")


@app.command("index")
def index_cmd(embed: bool = typer.Option(True)) -> None:
    """Chunk new/changed documents into the FTS index (and embed if installed)."""
    _index(db.connect(), embed)


@app.command("build-dist")
def build_dist_cmd(
    out: Optional[Path] = typer.Option(None, help="default data/vrhsudrs-dist.db"),
    compress: bool = typer.Option(True, help="zlib the text columns (~1.8 GB smaller)"),
) -> None:
    """Build the slim read-only database copy that ships to end users."""
    import logging

    from . import dist

    logging.basicConfig(level=logging.INFO, format="%(message)s")
    path = dist.build(dst=out, compress=compress)
    typer.echo(f"{path} ({path.stat().st_size / 2**30:.2f} GiB)")


@app.command("build-onnx")
def build_onnx_cmd(
    model: Optional[str] = typer.Option(None, help=f"default {config.EMBED_MODEL}"),
    quantize: bool = typer.Option(True, help="int8 dynamic quantization (~4x smaller)"),
) -> None:
    """Export the embedding model to data/model/ as ONNX — the query encoder."""
    from . import embed

    name = model or config.EMBED_MODEL
    path = embed.export_onnx(name, quantize=quantize)
    typer.echo(f"{path} ({path.stat().st_size / 1e6:.0f} MB)")

    # The stored index came from the torch weights; a query encoder that drifts
    # from them silently degrades every semantic search.
    import numpy as np

    probe = ["upad u šaht naknada štete", "otkaz ugovora o radu zbog tehnološkog viška",
             "naknada nematerijalne štete za pretrpljeni strah"]
    a = np.array(embed.encode(probe, name, query=True, prefer_onnx=False))
    b = np.array(embed.encode(probe, name, query=True, prefer_onnx=True))
    cos = (a * b).sum(1)
    typer.echo(f"cosine(torch, onnx) min={cos.min():.5f} mean={cos.mean():.5f}")
    if cos.min() < 0.99:
        typer.secho(f"WARNING: cosine {cos.min():.4f} < 0.99 — the ONNX encoder drifts "
                    f"from the weights that built the index. Re-run with --no-quantize.",
                    fg="red")
        raise typer.Exit(1)


@app.command("build-vectors")
def build_vectors_cmd() -> None:
    """Quantize chunks_vec into data/vectors.i8 — the matrix the server searches."""
    from . import vectors
    from .db import get_state

    conn = db.connect()
    model = get_state(conn, "embed_model")
    if not model:
        raise typer.BadParameter("no embed_model in state; run `vrhsudrs index` first")
    n = vectors.build(conn, model)
    vp, ip, _ = vectors.paths()
    typer.echo(f"{n} vectors, {vp.stat().st_size / 1e6:.0f} MB -> {vp}")


@app.command()
def search(
    query: str,
    k: int = typer.Option(5, "-k", "--k", help="number of results"),
    court: Optional[str] = None,
    matter: Optional[str] = None,
    registrant: Optional[str] = None,
    kind: Optional[str] = None,
    mode: str = "hybrid",
) -> None:
    """Quick search from the terminal (same engine as the MCP tool)."""
    from .search import search as do

    for r in do(db.connect(), query, k, court=court, matter=matter, registrant=registrant,
                kind=kind, mode=mode):
        typer.echo(f"[{r['id']}] {r['case_no'] or r['title']} | {r['court'] or r['kind']} | "
                   f"{r['decision_date'] or ''}\n    {r['url']}\n    {r['snippet'][:300]}\n")


@app.command()
def export(fmt: str = typer.Option("md", "--format", help="md | jsonl"),
           out: Path = typer.Option(None, help="output dir (md) or file (jsonl)"),
           since: Optional[str] = typer.Option(None, help="md only: updated_at >= ISO date")) -> None:
    """Export documents as Markdown files or chunks as JSONL."""
    from .export import export_jsonl, export_md

    conn = db.connect()
    if fmt == "md":
        n = export_md(conn, out or config.DATA_DIR / "md", since)
    elif fmt == "jsonl":
        n = export_jsonl(conn, out or config.DATA_DIR / "chunks.jsonl")
    else:
        raise typer.BadParameter("format must be md or jsonl")
    typer.echo(f"exported {n}")


@app.command()
def stats() -> None:
    """Coverage and queue status."""
    conn = db.connect()
    rows = conn.execute(
        """SELECT kind, coalesce(court,'-') court, status, count(*) n,
                  max(decision_date) newest FROM documents GROUP BY 1,2,3 ORDER BY 1,2,3""")
    for r in rows:
        typer.echo(f"{r['kind']:15} {r['court']:4} {r['status']:8} {r['n']:7}  {r['newest'] or ''}")
    ch = conn.execute("SELECT count(*), sum(embedded) FROM chunks").fetchone()
    typer.echo(f"chunks: {ch[0]}  embedded: {ch[1] or 0}")
    for r in conn.execute("SELECT key, value FROM state ORDER BY key"):
        typer.echo(f"state {r['key']} = {r['value']}")
    for r in conn.execute(
            """SELECT l.code, count(a.id) n, l.fetched_at FROM laws l
               LEFT JOIN law_articles a ON a.law_code=l.code GROUP BY l.code ORDER BY l.code"""):
        typer.echo(f"law {r['code']:6} {r['n']:5} articles  fetched {r['fetched_at']}")


@app.command("sync-ustavni")
def sync_ustavni_cmd(
        full: bool = typer.Option(False, "--full", help="list all decisions, not only new ones"),
        limit: Optional[int] = typer.Option(None, help="max full texts to fetch this run"),
        since: Optional[str] = typer.Option(None, help="ISO date; fetch no decision older than "
                                            "this (saved: later runs respect it). 'all' clears it."),
        index: bool = typer.Option(True, help="chunk + embed afterwards"),
        embed: bool = typer.Option(True)) -> None:
    """Constitutional Court decisions from ustavni.sud.rs (court='us')."""
    from datetime import date

    from . import ustavni
    from .http import Client

    conn = db.connect()
    if since == "all":
        conn.execute("DELETE FROM state WHERE key='horizon:us'")
        conn.commit()
    elif since:
        date.fromisoformat(since)
        db.set_state(conn, "horizon:us", since)
        conn.commit()
    if h := db.get_state(conn, "horizon:us"):
        typer.echo(f"horizon: Ustavni sud from {h}")
    client = Client()
    started = now()
    try:
        res = ustavni.sync(client, conn, full=full, limit=limit)
    finally:
        client.close()
    conn.execute(
        """INSERT INTO runs(mode, started_at, finished_at, listed, new_docs, fetched, errors, note)
           VALUES('ustavni',?,?,?,?,?,?,?)""",
        (started, now(), res["listed"], res["new"], res["fetched"], res["errors"],
         "full" if full else "incremental"))
    conn.commit()
    typer.echo(json.dumps(res))
    if index:
        _index(conn, embed)


@app.command("portal-links")
def portal_links_cmd(
        cookie: str = typer.Option(..., "--cookie", envvar="PORTAL_JSESSIONID",
                                   help="JSESSIONID after solving the CAPTCHA in a browser"),
        section: Optional[list[str]] = typer.Option(None, "--section", "-s",
                                                    help="sudska-praksa, sentence, "
                                                    "pravna-shvatanja, bilteni-sudske-prakse"),
        restart: bool = typer.Option(False, help="start from page 1, ignore the saved cursor")) -> None:
    """List links on sudskapraksa.sud.rs (metadata only; resumes from the saved page)."""
    from . import portal
    from .http import Client

    sections = section or list(portal.SECTIONS)
    bad = [s for s in sections if s not in portal.SECTIONS]
    if bad:
        raise typer.BadParameter(f"unknown section(s) {bad}")
    conn = db.connect()
    client = Client(cookies={"JSESSIONID": cookie.strip().strip('"')})
    try:
        for s in sections:
            try:
                typer.echo(json.dumps(portal.list_links(client, conn, s, restart=restart)))
            except portal.CaptchaRequired as e:
                typer.echo(f"CAPTCHA ponovo ({e}). Reši je u browseru i pokreni sa novim "
                           "JSESSIONID-om; nastavlja se od sačuvane strane.", err=True)
                raise typer.Exit(2)
    finally:
        client.close()


@app.command("portal-fetch")
def portal_fetch_cmd(
        section: Optional[list[str]] = typer.Option(None, "--section", "-s"),
        limit: Optional[int] = typer.Option(None, help="max files to fetch this run"),
        skip_supreme: bool = typer.Option(True, help="skip everything from the Supreme Court "
                                          "(already from vrh.sud.rs)"),
        since: Optional[str] = typer.Option(None, help="ISO date; fetch nothing older (saved: "
                                            "later runs respect it). 'all' clears it."),
        index: bool = typer.Option(True, help="chunk + embed afterwards"),
        embed: bool = typer.Option(True)) -> None:
    """Download full texts of listed sudskapraksa.sud.rs documents (public, no cookie)."""
    from . import portal
    from .http import Client

    from datetime import date

    conn = db.connect()
    if since == "all":
        conn.execute("DELETE FROM state WHERE key='horizon:portal'")
        conn.commit()
    elif since:
        date.fromisoformat(since)
        db.set_state(conn, "horizon:portal", since)
        conn.commit()
    if h := db.get_state(conn, "horizon:portal"):
        typer.echo(f"horizon: portal from {h}")
    client = Client()
    started = now()
    try:
        res = portal.fetch_pending(client, conn, sections=section, skip_supreme=skip_supreme,
                                   limit=limit)
    finally:
        client.close()
    conn.execute(
        """INSERT INTO runs(mode, started_at, finished_at, fetched, errors, note)
           VALUES('portal',?,?,?,?,?)""",
        (started, now(), res["fetched"], res["errors"], ",".join(section or [])))
    conn.commit()
    typer.echo(json.dumps(res))
    if index:
        _index(conn, embed)


@app.command("portal-ocr")
def portal_ocr_cmd(
        workers: int = typer.Option(4, help="parallel tesseract processes"),
        limit: Optional[int] = typer.Option(None, help="max scans this run"),
        index: bool = typer.Option(True, help="chunk + embed afterwards"),
        embed: bool = typer.Option(True)) -> None:
    """OCR scanned PDFs from sudskapraksa.sud.rs (needs tesseract with srp, srp_latn)."""
    from . import portal
    from .http import Client

    conn = db.connect()
    client = Client()
    try:
        res = portal.ocr_pending(client, conn, workers=workers, limit=limit)
    finally:
        client.close()
    typer.echo(json.dumps(res))
    if index:
        _index(conn, embed)


@app.command("sync-laws")
def sync_laws_cmd(law: Optional[list[str]] = typer.Option(
        None, "--law", help="law code (ZPP, ZOO, ZKP...); repeatable; default all")) -> None:
    """Download consolidated law texts from pravno-informacioni-sistem.rs."""
    from .laws import LAWS, sync_laws

    codes = [c.upper() for c in law] if law else None
    bad = [c for c in codes or [] if c not in LAWS]
    if bad:
        raise typer.BadParameter(f"unknown law {bad}; known: {', '.join(LAWS)}")
    conn = db.connect()
    for code, res in sync_laws(conn, codes).items():
        typer.echo(f"{code:6} {res if res else 'unchanged'}")


@app.command("serve-mcp")
def serve_mcp(http: Optional[str] = typer.Option(
        None, help="host:port for streamable HTTP (e.g. 127.0.0.1:8765); default stdio")) -> None:
    """Run the MCP server."""
    from .mcp_server import run

    run(http)


@app.command()
def bench(
    query: str = typer.Option("otkaz ugovora o radu zbog tehnološkog viška", help="query to time"),
    k: int = typer.Option(10, "-k", "--k"),
    repeats: int = typer.Option(5, help="warm searches per mode"),
    cold: bool = typer.Option(True, help="also time a first search in a fresh process"),
) -> None:
    """Time the search path: cold first query (fresh process) and warm steady state."""
    import statistics
    import subprocess
    import sys
    import time

    if cold:
        # A fresh interpreter is the only honest way to see what the MCP client's
        # very first search_case_law call pays: imports, model load, page faults.
        code = (
            "import time,sys;t0=time.perf_counter();"
            "from vrhsudrs import db;from vrhsudrs.search import search;"
            "c=db.connect();t1=time.perf_counter();"
            f"search(c,{query!r},{k},mode='hybrid');t2=time.perf_counter();"
            "print(f'{(t1-t0)*1000:.0f} {(t2-t1)*1000:.0f}')"
        )
        t0 = time.perf_counter()
        p = subprocess.run([sys.executable, "-c", code], capture_output=True, text=True)
        total = (time.perf_counter() - t0) * 1000
        if p.returncode == 0 and p.stdout.strip():
            imp, first = (float(x) for x in p.stdout.split()[-2:])
            typer.echo(f"cold  import+connect {imp:8.0f} ms   first search {first:8.0f} ms"
                       f"   (process total {total:.0f} ms)")
        else:
            typer.echo(f"cold  FAILED: {(p.stderr or p.stdout).strip().splitlines()[-1:]}")

    from .search import search as do

    conn = db.connect()
    for mode in ("keyword", "semantic", "hybrid"):
        times = []
        n = 0
        for _ in range(max(1, repeats)):
            t = time.perf_counter()
            n = len(do(conn, query, k, mode=mode))
            times.append((time.perf_counter() - t) * 1000)
        typer.echo(f"warm  {mode:8} min {min(times):8.1f} ms   median "
                   f"{statistics.median(times):8.1f} ms   max {max(times):8.1f} ms   rows={n}")


if __name__ == "__main__":
    app()
