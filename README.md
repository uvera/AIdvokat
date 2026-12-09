# vrhsudrs

Scraper sudske prakse Vrhovnog suda Srbije (www.vrh.sud.rs) + MCP server za pretragu,
da Claude Code, Cursor, ChatGPT ili bilo koji MCP klijent koristi praksu kao RAG izvor.

Šta se skuplja:
- **Odluke** Vrhovnog suda (`sc`), Vrhovnog kasacionog suda (`vks`), Vrhovnog suda Srbije (`vs`)
- **Bilteni**, **pravna shvatanja/stavovi**, **izabrane sentence**, **ujednačavanje prakse**, referati (PDF → tekst)

Sve živi u jednoj SQLite bazi: `data/vrhsudrs.db` (FTS5 + sqlite-vec), plus dva
sidecar-a koje pretraga koristi: `data/vectors.i8` (int8 matrica vektora) i
`data/model/` (ONNX enkoder upita).

## Instalacija

Za pretragu (MCP server) ne treba torch:

```bash
python3 -m venv .venv
.venv/bin/pip install -e '.[dev]'
```

Za punjenje baze i embedovanje treba (torch, ~1 GB):

```bash
.venv/bin/pip install torch --index-url https://download.pytorch.org/whl/cpu
.venv/bin/pip install -e '.[embed,build,dev]'
```

### Posle indeksiranja: izgradi ono što pretraga koristi

```bash
vrhsudrs build-onnx      # data/model/  — int8 ONNX enkoder, izvezen iz istih težina
vrhsudrs build-vectors   # data/vectors.i8 — int8 kopija chunks_vec
```

`build-onnx` sam proveri `cosine(torch, onnx)` i padne ako je < 0.99, da query
enkoder nikad ne odluta od težina kojima je indeks napravljen.

### Zašto ne sqlite-vec za upite

`vec0` nema ANN indeks, pa je svaki semantički upit bio linearni skan 722 MB
unutar SQLite-a. Izmereno na 492.503 chunk-a (384 dim):

| | recall@300 | upit | na disku |
|---|---|---|---|
| sqlite-vec float32 | 1.000 | 622 ms | 722 MB |
| numpy int8 (`vectors.i8`) | 0.944 | 126 ms | 189 MB |
| binarna kvantizacija | 0.018–0.220 | 113 ms | 24 MB |

Binarna je testirana i odbačena: 384 dimenzije su premalo i e5 vektori nisu
centrirani (‖mean‖ = 0.94), pa recall pada i uz float rescore.
`chunks_vec` ostaje u radnoj bazi (indeksiranje piše tamo) ali se ne pakuje.

## Korišćenje

```bash
vrhsudrs backfill --years 3          # prvo punjenje (~10h za 3 godine), može da se prekine i nastavi
vrhsudrs sync                        # periodično: samo novo od referentnog datuma
vrhsudrs sync --full-listing --sections   # povremeno: kasno objavljene odluke, uklanjanja, bilteni/sentence
vrhsudrs prefetch "несавестан држалац одржај"   # odmah povuci jednu temu (ćirilica!)
vrhsudrs search "nesavesni držalac održaj" -k 5
vrhsudrs search '"revizioni šaht"'   # navodnici = FTS5 fraza, bukvalno ta formulacija
vrhsudrs eval                        # p@k, recall@k i p50/p95 latencija po modu
vrhsudrs bench                       # hladan start (nov proces) + ustaljena latencija
vrhsudrs stats
vrhsudrs export --format md          # Markdown + YAML frontmatter → data/md/
vrhsudrs export --format jsonl       # chunkovi sa metapodacima → data/chunks.jsonl
```

(`vrhsudrs` = `.venv/bin/vrhsudrs` ako venv nije aktiviran.)

### Referentni datum / inkrementalno povlačenje
- `state.max_decision_date:<court>` = najnoviji datum odluke viđen u bazi.
- `sync` lista samo odluke od `max_decision_date − 90 dana` (odluke se objavljuju sa zakašnjenjem), poredi po URL-u i povlači samo nove.
- `state.horizon` (postavlja `backfill --since/--years`) = ništa starije se ne povlači, ni u kasnijim sync-ovima. `backfill --since all` ga briše.
- `state.horizon:us` (postavlja `sync-ustavni --since`) = isto to za Ustavni sud; starije odluke ostaju samo izlistane (`pending`), pun tekst se ne povlači. `--since all` ga briše.
- Prekid (Ctrl+C) je bezbedan: red čekanja su `documents.status='pending'`.

Periodika bez systemd-a — npr. crontab (`crontab -e`):
```
0 4 * * *  cd ~/projects/vrhsudrs && .venv/bin/vrhsudrs sync >> data/sync.log 2>&1
0 5 * * 0  cd ~/projects/vrhsudrs && .venv/bin/vrhsudrs sync --full-listing --sections >> data/sync.log 2>&1
30 4 * * *  cd ~/projects/vrhsudrs && .venv/bin/vrhsudrs sync-ustavni >> data/ustavni.log 2>&1
0 6 * * 0  cd ~/projects/vrhsudrs && .venv/bin/vrhsudrs sync-laws >> data/laws.log 2>&1
```

## MCP server

Alati:
- sudska praksa: `search_case_law`, `get_document`, `list_filters`, `get_stats`
- zakoni: `get_law_article` (tačan tekst člana), `search_law`
- podnesci: `list_templates`, `get_template` (šablon + obavezna polja + rokovi + tekst citiranih članova + pravila stila), `get_drafting_guide` (ceo pravilnik stila)
- prompt `sastavi_podnesak(tip, cinjenice)`: šablon → zakoni → praksa → nacrt

Pretraga radi na latinici i ćirilici, sa ili bez dijakritika. Rezultati nose URL izvora.

### Ustavni sud

```bash
vrhsudrs sync-ustavni --full   # prvi put: ~21.400 odluka sa ustavni.sud.rs (~15 h na 2,5 s/zahtev)
vrhsudrs sync-ustavni          # inkrementalno: samo nove odluke, pa chunk + embedding
```

Odluke idu u istu bazu kao `court='us'` (registri Уж, IУз...), pa ih `search_case_law`
nalazi zajedno sa praksom Vrhovnog suda; filter `court="us"`.

### Portal sudske prakse (sudskapraksa.sud.rs)

Apelacioni, viši, Upravni i Privredni apelacioni sud: odluke, sentence, pravna shvatanja,
bilteni. Pretraga (lista) je iza reCAPTCHA-e: rešiš je **ručno u browseru** (prazna
pretraga), iz DevTools → Application → Cookies kopiraš `JSESSIONID`. CAPTCHA se ne rešava
automatski. Detalji i fajlovi odluka su javni, za njih cookie ne treba.

```bash
PORTAL_JSESSIONID=... vrhsudrs portal-links   # lista sve 4 sekcije (~76.700 stavki, ~65 min)
vrhsudrs portal-fetch                         # .odt/.pdf/.doc → tekst, pa chunk + embedding
```

- `portal-links` čuva stranu po sekciji (`state.portal:page:<sekcija>`, sort od najstarijeg).
  Kad sajt ponovo traži CAPTCHA, staje sa kodom 2: reši je ponovo i pokreni sa novim cookie-jem.
- `portal-fetch` preskače sve od Vrhovnog suda (odluke, biltene, sentence, shvatanja;
  `--no-skip-supreme` da ih ipak skine), jer već dolaze sa vrh.sud.rs; ostaju `status='removed'`.
- `portal-fetch --since 2018-01-01` (sačuvano u `state.horizon:portal`): starije se ne skida;
  bilteni bez datuma idu po godini iz naslova.
- Stari `.doc` fajlovi idu preko LibreOffice-a (`soffice --headless`).
- Skenirani PDF-ovi (oko 15%) dobijaju `scan: needs OCR`; `vrhsudrs portal-ocr --workers 4`
  ih OCR-uje tesseract-om (`srp+srp_latn`, paket `tesseract-data-srp`, ~4 s/strana po procesu).
- Sentence sa istim `nid` kao odluka u sudskoj praksi su isti dokument: preskaču se.
- Na 5xx klijent duplira pauzu između zahteva (do 10 s), pa je postepeno vraća. Strana liste
  od 100 koja uporno vraća 500 uzima se kao 4×25; mala strana koja i dalje pada se preskače.
- U bazi: `court='portal'`, sud / materija / upisnik u `section_path`.

### Zakoni i šabloni podnesaka

```bash
vrhsudrs sync-laws            # 13 zakona sa pravno-informacioni-sistem.rs (~30 s)
vrhsudrs sync-laws --law ZPP  # samo jedan
```

Zakoni: ZPP, ZOO, ZKP, KZ, ZVP, ZIO, Zakon o uređenju sudova, Zakon o sudskim taksama,
ZOSPO, Porodični zakon, Zakon o nasleđivanju, Zakon o radu, Zakon o posredovanju (registar u
`src/vrhsudrs/laws.py`, `LAWS`). Ponovno pokretanje osvežava samo izmenjene zakone; dodaj ga
u nedeljni cron.

Šabloni su u `src/vrhsudrs/templates/*.md` (TOML zaglavlje između `+++` + Markdown telo sa
`{{POLJIMA}}`): tužba (opšta, naknada štete), odgovor na tužbu, žalba, revizija, predlog za
privremenu meru, krivična prijava, privatna krivična tužba, žalba u krivici, zahtev za zaštitu
zakonitosti. Novi šablon = novi `.md` fajl; `pytest` proverava format i reference na članove.

`templates/_stil.md` je pravilnik „u duhu advokata”: ton, rubrum, činjenice sa dokazima,
petitum („USVAJA SE … u celosti, pa se OBAVEZUJE …”), kamata i troškovi, gde sme sudska praksa
(ne u tužbi; kratko u žalbi/reviziji), razlozi pravnih lekova i lista za proveru. Sekcije
(`## tuzba`, `## revizija`…) se automatski prilažu uz `get_template`; primedbe advokata se
unose ovde.
Server ne generiše tekst sam — to radi klijentski model; nacrt uvek mora da pregleda advokat.

**Claude Code**
```bash
claude mcp add vrhsudrs -- ~/projects/vrhsudrs/.venv/bin/vrhsudrs serve-mcp
```

**Cursor** — `~/.cursor/mcp.json`:
```json
{ "mcpServers": { "vrhsudrs": { "command": "/home/dusan/projects/vrhsudrs/.venv/bin/vrhsudrs", "args": ["serve-mcp"] } } }
```

**ChatGPT / udaljeni klijenti** — HTTP transport, pa javni URL preko tunela:
```bash
vrhsudrs serve-mcp --http 127.0.0.1:8765      # endpoint: http://127.0.0.1:8765/mcp
cloudflared tunnel --url http://127.0.0.1:8765
```

**Claude Desktop (Windows, bez Pythona)** — jedan `.exe` sa ugrađenim Pythonom i bazom:
```bash
vrhsudrs build-onnx && vrhsudrs build-vectors && vrhsudrs build-dist
./deploy/build_windows.sh        # → dist/vrhsudrs-setup.exe
```
Korisnik pokrene `.exe` (raspakuje `vrhsudrs\` folder), pa dupli klik na `INSTALIRAJ.cmd`,
pa restart Claude Desktop-a. Radi i na free tieru. Detalji: `deploy/win/PROCITAJ.txt`.

Paket sadrži i semantičku pretragu: `onnxruntime` + int8 ONNX enkoder (118 MB) i
`data/vectors.i8` (189 MB), umesto `torch`/`sentence-transformers` (~1 GB), koji
su ranije bili ispušteni pa je na Windowsu radio samo BM25. Novi wheel-ovi
(numpy, onnxruntime, tokenizers i njihove zavisnosti) su ~38 MB.

Baza se pakuje kao `build-dist` kopija: contentless FTS, bez `chunks_vec`, tekst
pod zlib-om. To je pre svega dobitak **na disku korisnika** (4.33 → ~1.1 GiB), pa
i manje I/O po upitu i manje toga što Defender skenira. Sam `.exe` ne pada
proporcionalno, jer je 7z LZMA2 taj tekst i ranije kompresovao — zlib unutar baze
mu čak malo odmaže. Ako ti je prioritet veličina `.exe`-a a ne brzina na disku:
`vrhsudrs build-dist --no-compress`.

**Bez MCP-a** — `vrhsudrs export --format md` i ubaci folder kao dokumentaciju/knowledge.

## Podešavanja (env)
| Var | Default | |
|---|---|---|
| `VRHSUDRS_DATA` | `./data` | lokacija baze i PDF-ova |
| `VRHSUDRS_DELAY` | `2.5` | sekundi između zahteva (robots.txt traži 10) |
| `VRHSUDRS_LOOKBACK_DAYS` | `90` | koliko unazad od referentnog datuma `sync` gleda |
| `VRHSUDRS_EMBED_MODEL` | `intfloat/multilingual-e5-small` | `BAAI/bge-m3` = bolje, ~6× sporije na CPU-u |
| `VRHSUDRS_CHUNK_CHARS` | `1500` | ≈450 tokena, ispod limita od 512 za e5 |
| `VRHSUDRS_MODEL_DIR` | `./data/model` | ONNX enkoder upita |
| `VRHSUDRS_ONNX_THREADS` | `2` | threadovi za enkoder (upit je ~15 tokena) |
| `VRHSUDRS_SEARCH_THREADS` | `min(8, jezgra)` | threadovi za KNN nad `vectors.i8` |

Promena embedding modela automatski gradi vektore ispočetka pri sledećem `vrhsudrs index`.

## Napomene
- Pretraga je hibridna: BM25 (FTS5, folded latinica) + vektori, spojeni kroz RRF sa težinama
  `keyword 1.0 / semantic 0.15` (podešeno na `evals/`). Na referentnim upitima keyword deo je jači od e5-small.
- Sajt sam ima ključnu reč pretragu koja razume samo ćirilicu — zato `prefetch` traži ćirilicu.
- Ustavni sud i ESLJP su na sajtu samo eksterni linkovi — nisu obuhvaćeni.
