+++
id = "privatna-krivicna-tuzba"
naziv = "Privatna krivična tužba"
oblast = "krivica"
opis = "Optužni akt oštećenog za krivična dela koja se gone po privatnoj tužbi (npr. uvreda, laka telesna povreda u određenim slučajevima, oštećenje tuđe stvari — proveri u KZ da li se delo goni po privatnoj tužbi)."
pravni_osnov = ["ZKP:64", "ZKP:65", "ZKP:499", "ZKP:500"]
pretraga_prakse = "privatna tužba rok tri meseca saznanje za delo i učinioca"
rokovi = [
  "3 meseca od dana kada je oštećeni saznao za krivično delo i osumnjičenog (ZKP čl. 65 st. 2). Rok je prekluzivan.",
]
napomene = [
  "Podnosi se nadležnom (po pravilu osnovnom) sudu, ne tužilaštvu (ZKP čl. 65 st. 1).",
  "Proveri u KZ da li se konkretno delo goni po privatnoj tužbi (u članu stoji 'Gonjenje se preduzima po privatnoj tužbi') — koristi get_law_article za KZ.",
  "Sadržina je ista kao za optužni predlog (ZKP čl. 500): lični podaci okrivljenog, kratak opis dela, zakonski naziv dela, sud, predlog dokaza sa naznakom činjenica, predlog vrste i mere sankcije.",
  "Podnosi se u potrebnom broju primeraka za sud i okrivljenog (ZKP čl. 499 st. 4).",
  "Ako je oštećeni greškom podneo krivičnu prijavu u roku od 3 meseca, ona se smatra blagovremenom privatnom tužbom (ZKP čl. 65 st. 3).",
  "Plaća se sudska taksa na privatnu tužbu.",
]

[[polja]]
ime = "sud"
opis = "Osnovni sud u ..."
obavezno = true

[[polja]]
ime = "privatni_tuzilac"
opis = "Oštećeni: ime, adresa, JMBG"
obavezno = true

[[polja]]
ime = "okrivljeni"
opis = "Ime, prezime, adresa, JMBG, ostali lični podaci koji su poznati"
obavezno = true

[[polja]]
ime = "delo"
opis = "Opis radnje, vreme, mesto; datum kada je oštećeni saznao za delo i učinioca"
obavezno = true

[[polja]]
ime = "dokazi"
opis = "Dokazi sa naznakom koje činjenice se njima dokazuju"
obavezno = true
+++
{{SUD}}

**PRIVATNI TUŽILAC:** {{PRIVATNI_TUZILAC}}, iz {{ADRESA}}, JMBG {{JMBG}}, koga zastupa {{PUNOMOCNIK}}, advokat iz {{PUNOMOCNIK_ADRESA}}, po punomoćju u prilogu (izostavi ako nema punomoćnika)

**OKRIVLJENI:** {{OKRIVLJENI}}, sin/kći {{IME_RODITELJA}}, rođen/a {{DATUM_ROĐENJA}} u {{MESTO_ROĐENJA}}, sa prebivalištem u {{ADRESA}}, JMBG {{JMBG}}

# PRIVATNA KRIVIČNA TUŽBA

zbog krivičnog dela {{NAZIV_DELA}} iz člana {{ČLAN}} Krivičnog zakonika

## Opis dela

Okrivljeni je dana {{DATUM}}, u {{MESTO}}, svestan svog dela i hteći njegovo izvršenje, {{ZAKONSKI OPIS}} tako što je {{RADNJA — kratko i konkretno, kao dispozitiv presude; kod uvrede tačne reči, mesto i način objavljivanja}},

čime je izvršio krivično delo {{NAZIV_DELA}} iz člana {{ČLAN}} stav {{STAV}} Krivičnog zakonika.

Privatni tužilac je za delo i učinioca saznao dana {{DATUM_SAZNANJA}}, te je tužba podneta u roku iz ZKP čl. 65 st. 2.

## Obrazloženje

(Obavezno: za SVAKO obeležje dela poseban pasus — obeležje iz člana KZ (get_law_article) → koja činjenica ga ispunjava → dokaz.)

{{1. Radnja izvršenja: zakon traži „...”; okrivljeni je ... (kod uvrede: tačne reči i zašto su objektivno uvredljive); dokaz: ...}}

{{2. Javnost / pred više lica / putem mreže (ako je kvalifikatorna okolnost): ...; dokaz: ...}}

{{3. Umišljaj: okrivljeni je bio svestan ... i hteo ..., što proizlazi iz ...}}

{{4. Nema osnova isključenja protivpravnosti ili kažnjivosti (npr. kod uvrede — izjava nije data u ozbiljnoj kritici ni u vršenju službene dužnosti, KZ čl. 170 st. 4).}}

{{5. Posledice po privatnog tužioca i zašto je predložena sankcija primerena.}}

## Predlog dokaza

1. Saslušanje privatnog tužioca — o okolnostima {{OKOLNOSTI}}
2. Saslušanje svedoka {{SVEDOK}}, iz {{ADRESA}} — o okolnostima {{OKOLNOSTI}}
3. Čitanje/uvid u {{ISPRAVA}} — radi dokazivanja {{ČINJENICA}}
4. Saslušanje okrivljenog

## Predlog

Predlaže da sud zakaže glavni pretres, izvede predložene dokaze, okrivljenog oglasi krivim i izrekne mu {{kaznu/meru — vrsta i visina}}, te ga obaveže da privatnom tužiocu naknadi troškove krivičnog postupka.

{{Imovinskopravni zahtev: privatni tužilac ističe zahtev u iznosu od ... dinara (ZKP čl. 252).}}

U {{MESTO}}, dana {{DATUM}}

&nbsp;&nbsp;&nbsp;&nbsp;Punomoćnik privatnog tužioca, advokat {{PUNOMOCNIK}} (ili: Privatni tužilac)
&nbsp;&nbsp;&nbsp;&nbsp;\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_

**Prilozi:** dokazi; primerak za okrivljenog; dokaz o uplati takse; punomoćje.
