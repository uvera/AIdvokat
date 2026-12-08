---
name: podnesak
description: Sastavi nacrt srpskog sudskog podneska u duhu advokata (tužba, odgovor na tužbu, žalba, revizija, predlog za privremenu meru, krivična prijava, privatna krivična tužba, zahtev za zaštitu zakonitosti) iz šablona, zakona i prakse iz vrhsudrs MCP servera. Koristi kad korisnik traži tužbu, žalbu, prijavu ili drugi podnesak, ili kad treba ispraviti nacrt po primedbama advokata.
---

# Podnesak u duhu advokata

Izvor istine za stil je MCP server `vrhsudrs` (fajl `src/vrhsudrs/templates/_stil.md`).
Ovde se pravila NE ponavljaju: učitaj ih preko alata.

## Tok rada

1. `list_templates` → izaberi šablon; `get_template(id)` → telo, polja, rokovi, `clanovi`, `stil`.
2. Ako tip nema šablon ili treba više pravila: `get_drafting_guide()` (ceo pravilnik) ili
   `get_drafting_guide("revizija")` za jednu sekciju.
3. Činjenice koje fale pitaj korisnika kratko, u jednoj poruci; ostalo ostavi kao [POLJE].
4. Zakon: samo iz `clanovi`, `get_law_article`, `search_law`. Nikad broj člana iz glave.
5. Praksa: `search_case_law` sa `pretraga_prakse`. U tužbi/odgovoru/predlogu NE ide u tekst
   (ni spisak, ni linkovi) — ide u Napomenu za korisnika. U žalbi/reviziji/ZZZ kratko, 1–3 odluke.
6. Napiši nacrt po `stil` pravilima, ODELJAK PO ODELJAK: svaki naslov i podnaslov šablona
   prepiši i popuni; nijedan ne preskači i ne sažimaj u jednu rečenicu. Obrazloženje zahteva
   po šemi A-B-V-G, pravnog leka po P-N-Z-U (opisano u `stil`). Zatim prođi sekciju
   `provera` stavku po stavku i dopiši ono što fali.
7. Izlaz: Claude Doc (ako je dostupan) ili Markdown; PDF ako korisnik traži. Napomena za
   korisnika (podaci koji fale, rokovi, korišćena praksa sa brojevima) ide ODVOJENO, iznad
   crte ili ispod nacrta, i završava rečenicom: „Nacrt je automatski sastavljen i mora ga
   proveriti advokat pre podnošenja.”

## Kad advokat da primedbu

Unesi je kao pravilo u odgovarajuću sekciju `src/vrhsudrs/templates/_stil.md` (i u šablon ako
menja strukturu), pokreni `.venv/bin/pytest`, pa ispravi nacrt.
