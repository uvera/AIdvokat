+++
id = "tuzba-opsta"
naziv = "Tužba (opšta, kondemnatorna ili deklaratorna)"
oblast = "parnica"
opis = "Tužba kojom se pokreće parnični postupak: zahtev za činidbu (isplata, predaja, činjenje) ili za utvrđenje prava/pravnog odnosa."
pravni_osnov = ["ZPP:98", "ZPP:192", "ZPP:194", "ZPP:100"]
pretraga_prakse = "sadržina tužbe određen tužbeni zahtev"
rokovi = [
  "Tužba nije vezana rokom, ali proveri zastarelost potraživanja (ZOO, odeljak o zastarelosti; opšti rok čl. 371) i posebne prekluzivne rokove.",
  "Podnesci se podnose najkasnije 15 dana pre ročišta (ZPP čl. 98 st. 5).",
]
napomene = [
  "Tužbeni zahtev (petitum) mora biti određen i podoban za izvršenje: tačan iznos, valuta, kamata od kada do isplate.",
  "Vrednost predmeta spora je obavezna kad zahtev nije novčani (ZPP čl. 192 st. 3); od nje zavise taksa, nadležnost i dozvoljenost revizije (prag 40.000 EUR, ZPP čl. 403 st. 3).",
  "Pravni osnov nije obavezan i ne vezuje sud (ZPP čl. 192 st. 4), ali ga navedi radi jasnoće.",
  "Tužilac iz inostranstva mora imenovati punomoćnika za prijem pismena, inače se tužba odbacuje (ZPP čl. 192 st. 2).",
  "Za tužbu za utvrđenje mora postojati pravni interes (ZPP čl. 194 st. 2); obrazloži ga.",
  "Sudska taksa se plaća po Zakonu o sudskim taksama (tarifni broj 1); priloži dokaz o uplati ili predlog za oslobođenje.",
]

[[polja]]
ime = "sud"
opis = "Stvarno i mesno nadležan sud, npr. Osnovni sud u Novom Sadu / Privredni sud u Beogradu"
obavezno = true

[[polja]]
ime = "tuzilac"
opis = "Ime i prezime/poslovno ime, adresa/sedište, JMBG/MB/PIB"
obavezno = true

[[polja]]
ime = "punomocnik_tuzioca"
opis = "Advokat: ime, adresa kancelarije (ako postoji)"
obavezno = false

[[polja]]
ime = "tuzeni"
opis = "Ime i prezime/poslovno ime, adresa/sedište, JMBG/MB/PIB ako su poznati"
obavezno = true

[[polja]]
ime = "vrednost_spora"
opis = "Iznos u dinarima"
obavezno = true

[[polja]]
ime = "cinjenice"
opis = "Hronološki opis događaja na kojima se zasniva zahtev"
obavezno = true

[[polja]]
ime = "dokazi"
opis = "Isprave, svedoci (ime, adresa), veštačenje, saslušanje stranaka"
obavezno = true

[[polja]]
ime = "zahtev"
opis = "Šta tačno tražiš od suda (iznos, kamata, predaja stvari, utvrđenje)"
obavezno = true
+++
{{SUD}}
{{ADRESA_SUDA}}

**TUŽILAC:** {{TUZILAC_IME}}, iz {{TUZILAC_ADRESA}}, JMBG/MB {{TUZILAC_ID}}, koga zastupa {{PUNOMOCNIK}}, advokat iz {{PUNOMOCNIK_ADRESA}}, po punomoćju u prilogu (izostavi ako nema punomoćnika)

**TUŽENI:** {{TUZENI_IME}}, iz {{TUZENI_ADRESA}}, JMBG/MB {{TUZENI_ID}}

**Radi:** {{PREDMET_SPORA}}
**Vrednost predmeta spora:** {{VREDNOST}} dinara

# T U Ž B A

## I. Činjenično stanje

1. {{CINJENICA_1}}
   *Dokaz:* {{DOKAZ_1}}

2. {{CINJENICA_2}}
   *Dokaz:* {{DOKAZ_2}}

(Svaku tvrdnju prati dokaz kojim se utvrđuje — ZPP čl. 192 st. 1.)

## II. Pravni osnov

{{PRAVNI_OSNOV — članovi zakona tačno kako ih vraća get_law_article — kratko, bez spiska sudske prakse}}

## III. Predlog dokaza

1. {{ISPRAVA}} — u prilogu
2. Saslušanje svedoka {{SVEDOK}}, iz {{ADRESA_SVEDOKA}}, o okolnostima {{OKOLNOSTI}}
3. Saslušanje stranaka
4. {{VESTACENJE — ako je potrebno, preko veštaka odgovarajuće struke, o okolnostima ...}}

Na osnovu izloženog, tužilac predlaže da sud, nakon sprovedenog postupka, donese sledeću

## P R E S U D U

**USVAJA SE** tužbeni zahtev tužioca {{TUZILAC_IME}} u celosti, pa se **OBAVEZUJE** tuženi {{TUZENI_IME}} da tužiocu {{TUZILAC_IME}} isplati iznos od {{IZNOS}} dinara, sa zakonskom zateznom kamatom počev od {{DATUM_DOSPELOSTI}} pa do isplate, kao i da mu naknadi troškove parničnog postupka sa zakonskom zateznom kamatom od dana izvršnosti presude do isplate, sve u roku od 15 dana od dana prijema pisanog otpravka presude, pod pretnjom prinudnog izvršenja.

(Za tužbu za utvrđenje: **UTVRĐUJE SE** da je/da postoji ..., što je tuženi dužan da prizna i trpi. Troškovi se opredeljuju po vrsti i iznosu najkasnije do kraja raspravljanja — ZPP čl. 163.)

U {{MESTO}}, dana {{DATUM}}

&nbsp;&nbsp;&nbsp;&nbsp;Punomoćnik tužioca, advokat {{PUNOMOCNIK}} (ili: Tužilac)
&nbsp;&nbsp;&nbsp;&nbsp;\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_

**Prilozi:** dokazi navedeni u tački III; punomoćje; dokaz o uplati sudske takse; primerak tužbe za tuženog.
