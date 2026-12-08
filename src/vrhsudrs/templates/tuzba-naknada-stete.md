+++
id = "tuzba-naknada-stete"
naziv = "Tužba za naknadu štete (materijalne i nematerijalne)"
oblast = "parnica"
opis = "Vanugovorna odgovornost: saobraćajna nezgoda, povreda na radu, ujed psa, pad na javnoj površini i sl. Pokriva materijalnu štetu (obična šteta, izmakla korist) i nematerijalnu (fizički bol, strah, umanjenje životne aktivnosti, naruženost)."
pravni_osnov = ["ZPP:98", "ZPP:192", "ZOO:154", "ZOO:155", "ZOO:185", "ZOO:189", "ZOO:200", "ZOO:376"]
pretraga_prakse = "naknada nematerijalne štete pretrpljeni fizički bolovi strah umanjenje životne aktivnosti visina naknade"
rokovi = [
  "Zastarelost: 3 godine od saznanja za štetu i štetnika, najkasnije 5 godina od nastanka štete (ZOO čl. 376).",
  "Ako je šteta prouzrokovana krivičnim delom sa dužim rokom zastarelosti krivičnog gonjenja, važi taj rok (ZOO čl. 377).",
]
napomene = [
  "Svaki vid nematerijalne štete traži se kao poseban iznos (fizički bol, strah, umanjenje životne aktivnosti, naruženost) — sud odlučuje o svakom posebno.",
  "Visina se po pravilu precizira posle medicinskog veštačenja; u tužbi navedi okvirne iznose i zadrži pravo preciziranja.",
  "Kamata na nematerijalnu štetu teče od dana presuđenja (presude prvog stepena), a na materijalnu od dana nastanka štete ili utvrđivanja visine (cene u vreme presuđenja, ZOO čl. 189 st. 2).",
  "Kod saobraćajnih nezgoda proveri da li je pre tužbe podnet odštetni zahtev osiguravaču (Zakon o obaveznom osiguranju u saobraćaju) — to je procesna pretpostavka za tužbu protiv osiguravača.",
  "Doprinos oštećenog (podeljena odgovornost, ZOO čl. 192) često umanjuje naknadu — u činjeničnom delu predupredi taj prigovor.",
  "Za orijentacione iznose naknada koristi search_case_law (Vrhovni sud/VKS, Rev predmeti) — to je podloga za tebe, ne ide u tužbu; brojeve predmeta navedi korisniku u napomeni van teksta tužbe.",
  "Petitum počinje sa: USVAJA SE tužbeni zahtev tužioca ... u celosti, pa se OBAVEZUJE tuženi da ...",
]

[[polja]]
ime = "sud"
opis = "Osnovni sud (opšta nadležnost) ili Privredni sud ako su obe strane privredni subjekti; mesno: prebivalište tuženog ili mesto štetnog događaja"
obavezno = true

[[polja]]
ime = "tuzilac"
opis = "Oštećeni: ime, adresa, JMBG"
obavezno = true

[[polja]]
ime = "tuzeni"
opis = "Štetnik, poslodavac, vlasnik opasne stvari ili osiguravač"
obavezno = true

[[polja]]
ime = "dogadjaj"
opis = "Kada, gde i kako je šteta nastala; ko je odgovoran i zašto"
obavezno = true

[[polja]]
ime = "povrede_i_steta"
opis = "Medicinska dokumentacija, troškovi lečenja, oštećene stvari, izgubljena zarada"
obavezno = true

[[polja]]
ime = "iznosi"
opis = "Iznos po svakom vidu štete"
obavezno = true

[[polja]]
ime = "dokazi"
opis = "Zapisnik policije, medicinska dokumentacija, računi, svedoci, veštačenje"
obavezno = true
+++
{{SUD}}

**TUŽILAC:** {{TUZILAC_IME}}, iz {{TUZILAC_ADRESA}}, JMBG {{TUZILAC_JMBG}}, koga zastupa {{PUNOMOCNIK}}, advokat iz {{PUNOMOCNIK_ADRESA}}, po punomoćju u prilogu (izostavi ako nema punomoćnika)

**TUŽENI:** {{TUZENI_IME}}, iz/sa sedištem u {{TUZENI_ADRESA}}, MB/JMBG {{TUZENI_ID}}

**Radi:** naknade štete
**Vrednost predmeta spora:** {{UKUPAN_IZNOS}} dinara

# T U Ž B A

## I. Štetni događaj

1. Dana {{DATUM_DOGADJAJA}}, u {{MESTO_DOGADJAJA}}, {{OPIS_DOGADJAJA}}.
   *Dokaz:* {{ZAPISNIK_POLICIJE / IZVEŠTAJ / SVEDOCI}}

2. Odgovornost tuženog: {{KRIVICA_ILI_OBJEKTIVNA_ODGOVORNOST — npr. tuženi je kao vozač postupio protivno ...; tuženi je imalac opasne stvari ...}}
   *Dokaz:* {{DOKAZ}}

## II. Pretrpljena šteta

**a) Nematerijalna šteta** (ZOO čl. 155, 200)
- pretrpljeni fizički bolovi: {{OPIS}} — {{IZNOS}} dinara
- pretrpljeni strah: {{OPIS}} — {{IZNOS}} dinara
- umanjenje životne aktivnosti: {{OPIS}} — {{IZNOS}} dinara
- naruženost: {{OPIS}} — {{IZNOS}} dinara

*Dokaz:* medicinska dokumentacija; veštačenje preko veštaka medicinske struke (ortoped/neuropsihijatar).

**b) Materijalna šteta** (ZOO čl. 185, 189)
- troškovi lečenja: {{IZNOS}} dinara — *Dokaz:* računi
- tuđa nega i pomoć: {{IZNOS}} dinara
- izgubljena zarada / izmakla korist: {{IZNOS}} dinara — *Dokaz:* potvrda poslodavca
- šteta na stvarima: {{IZNOS}} dinara — *Dokaz:* račun/veštačenje

## III. Obrazloženje tužbenog zahteva

(Svaki podnaslov je obavezan. Piši po šemi A-B-V-G: pravilo iz zakona → činjenice ovog predmeta → dokaz → zaključak. Bez spiska sudske prakse; praksu o iznosima daj u Napomeni za korisnika.)

### 1. Osnov odgovornosti tuženog

{{A. Pravilo: ZOO čl. 154 st. 1 (krivica — krivica se pretpostavlja) ili ZOO čl. 154 st. 2 i ZOO čl. 173 (opasna stvar/delatnost — objektivna odgovornost); za osiguravača: direktna tužba protiv osiguravača po zakonu o obaveznom osiguranju. Tekst iz get_law_article.}}

{{B. Činjenice: šta je tuženi tačno uradio ili propustio i zašto to ispunjava uslov (npr. „Tuženi je kao vozač prošao kroz crveno svetlo, čime je postupio protivno pravilima saobraćaja”; ili „Tuženi je vlasnik psa / imalac vozila, koje je opasna stvar”).}}

{{V. Dokaz: zapisnik o uviđaju, presuda u krivičnom/prekršajnom postupku, svedoci, veštačenje saobraćajne struke.}}

{{G. Zaključak: „Tuženi je odgovoran za štetu po osnovu ... . Tužilac ničim nije doprineo nastanku štete.”}}

### 2. Uzročna veza

{{Kako je baš ovaj događaj prouzrokovao baš ove povrede i troškove (datum povrede = datum događaja; lečenje počelo odmah; nema ranijih povreda istog dela tela). Dokaz: medicinska dokumentacija od dana događaja, veštačenje medicinske struke.}}

### 3. Visina nematerijalne štete (ZOO čl. 200)

{{Za SVAKI vid štete poseban pasus: (a) fizički bolovi — koliko dana jakog, srednjeg i slabog intenziteta, koje intervencije (operacije, imobilizacija, fizikalna terapija); (b) strah — primarni (u trenutku događaja) i sekundarni (tokom lečenja), intenzitet i trajanje; (c) umanjenje životne aktivnosti — procenat i šta tužilac više ne može (posao, sport, svakodnevni poslovi); (d) naruženost — stepen i gde se ožiljak vidi. Za svaki: traženi iznos i zašto je primeren (ZOO čl. 200 st. 2: značaj povređenog dobra i cilj naknade).}}

### 4. Visina materijalne štete (ZOO čl. 185, ZOO čl. 189, ZOO čl. 195)

{{Za SVAKU stavku: iznos, šta obuhvata i dokaz (račun br. ... od ..., potvrda poslodavca o razlici u zaradi za period ...). Ako se visina utvrđuje veštačenjem — navedi to.}}

### 5. Kamata

{{Nematerijalna šteta: od dana presuđenja, jer se visina određuje prema cenama u tom trenutku. Materijalna: od dana nastanka troška/štete (ZOO čl. 186), po svakoj stavci posebno; zatezna kamata po ZOO čl. 277.}}

### 6. Troškovi postupka

Tužilac traži naknadu troškova parničnog postupka (ZPP čl. 153), koje će opredeliti po vrsti i iznosu do kraja glavne rasprave (ZPP čl. 163).

Tužilac zadržava pravo da tužbeni zahtev precizira nakon izvedenog dokaza veštačenjem.

Na osnovu izloženog, tužilac predlaže da sud, nakon sprovedenog postupka, donese sledeću

## P R E S U D U

**USVAJA SE** tužbeni zahtev tužioca {{TUZILAC_IME}} iz {{TUZILAC_MESTO}} u celosti, pa se **OBAVEZUJE** tuženi {{TUZENI_IME}} iz {{TUZENI_MESTO}} da tužiocu na ime naknade nematerijalne štete isplati ukupan iznos od {{UKUPNO_NEMATERIJALNA}} dinara, i to:
- za pretrpljene fizičke bolove iznos od {{IZNOS}} dinara,
- za pretrpljeni strah iznos od {{IZNOS}} dinara,
- za duševne bolove zbog umanjenja životne aktivnosti iznos od {{IZNOS}} dinara,
- za duševne bolove zbog naruženosti iznos od {{IZNOS}} dinara,

sve sa zakonskom zateznom kamatom počev od dana presuđenja pa do isplate;

kao i da tužiocu na ime naknade materijalne štete isplati:
- na ime troškova lečenja iznos od {{IZNOS}} dinara, sa zakonskom zateznom kamatom počev od {{DATUM_RACUNA}} pa do isplate,
- na ime izmakle koristi iznos od {{IZNOS}} dinara, sa zakonskom zateznom kamatom počev od {{DATUM}} pa do isplate;

i da tužiocu naknadi troškove parničnog postupka sa zakonskom zateznom kamatom od dana izvršnosti presude do isplate,

sve u roku od 15 dana od dana prijema pisanog otpravka presude, pod pretnjom prinudnog izvršenja.

(Izostavi vidove štete koji se ne traže; iznosi i datumi moraju biti tačni.)

U {{MESTO}}, dana {{DATUM}}

&nbsp;&nbsp;&nbsp;&nbsp;Punomoćnik tužioca, advokat {{PUNOMOCNIK}} (ili: Tužilac {{TUZILAC_IME}})
&nbsp;&nbsp;&nbsp;&nbsp;\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_

**Prilozi:** dokazi navedeni uz činjenice; punomoćje; dokaz o uplati sudske takse.

Tužba se podnosi u {{BROJ}} primeraka (za sud i za svakog tuženog), sa prilozima za tuženog.
