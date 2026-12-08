+++
id = "revizija"
naziv = "Revizija (redovna i posebna)"
oblast = "parnica"
opis = "Vanredni pravni lek protiv pravnosnažne drugostepene presude; o njoj odlučuje Vrhovni sud."
pravni_osnov = ["ZPP:403", "ZPP:404", "ZPP:407", "ZPP:409", "ZPP:410"]
pretraga_prakse = "revizija dozvoljenost vrednost predmeta spora posebna revizija pravno pitanje od opšteg interesa"
rokovi = [
  "30 dana od dostavljanja drugostepene presude (ZPP čl. 403 st. 1).",
]
napomene = [
  "Revizija se izjavljuje isključivo preko advokata, osim kad je stranka advokat; inače je nedozvoljena (ZPP čl. 410 st. 2 tač. 2).",
  "Tekst ZPP još pominje 'Vrhovni kasacioni sud'; od 1.1.2024. nadležan je Vrhovni sud (Zakon o uređenju sudova 2023). U podnesku piši: Vrhovni sud.",
  "Revizija nije dozvoljena u imovinskopravnim sporovima ako vrednost pobijanog dela ne prelazi 40.000 EUR u dinarima na dan podnošenja tužbe (ZPP čl. 403 st. 3) — tada razmotri posebnu reviziju (ZPP čl. 404).",
  "Posebna revizija traži obrazloženje zašto je potrebno razmotriti pravno pitanje od opšteg interesa, ujednačiti praksu ili dati novo tumačenje — navedi suprotstavljene odluke sa brojevima predmeta (search_case_law).",
  "Revizija se ne može izjaviti zbog pogrešno utvrđenog činjeničnog stanja (ZPP čl. 407 st. 2). Ne prepisuj žalbu.",
  "Podnosi se prvostepenom sudu (ZPP čl. 409).",
  "Revizija ne zadržava izvršenje (ZPP čl. 406).",
]

[[polja]]
ime = "presude"
opis = "Prvostepena i drugostepena presuda: sud, broj, datum; datum dostavljanja drugostepene"
obavezno = true

[[polja]]
ime = "vrednost_spora"
opis = "Vrednost pobijanog dela i vrednost spora na dan podnošenja tužbe (EUR protivvrednost)"
obavezno = true

[[polja]]
ime = "vrsta"
opis = "Redovna (čl. 403) ili posebna (čl. 404)"
obavezno = true

[[polja]]
ime = "razlozi"
opis = "Pogrešna primena materijalnog prava / bitna povreda iz čl. 407"
obavezno = true

[[polja]]
ime = "punomocnik"
opis = "Advokat (obavezno)"
obavezno = true
+++
VRHOVNOM SUDU
Beograd
preko
{{PRVOSTEPENI_SUD}}
Posl. br. {{BROJ_PREDMETA_PRVI_STEPEN}}

**TUŽILAC:** {{TUZILAC}}
**TUŽENI:** {{TUZENI}}

**Vrednost predmeta spora:** {{VREDNOST}} dinara (protivvrednost {{EUR}} EUR na dan podnošenja tužbe)

# R E V I Z I J A

{{tužioca/tuženog}}, preko punomoćnika {{ADVOKAT}}, advokata iz {{MESTO_ADVOKATA}}, protiv presude {{DRUGOSTEPENI_SUD}} posl. br. {{BROJ_DRUGOSTEPENE}} od {{DATUM_DRUGOSTEPENE}}, kojom je {{potvrđena/preinačena}} presuda {{PRVOSTEPENI_SUD}} posl. br. {{BROJ_PRVOSTEPENE}} od {{DATUM_PRVOSTEPENE}}. Drugostepena presuda dostavljena je {{DATUM_DOSTAVLJANJA}}.

Revizija se izjavljuje zbog:
- pogrešne primene materijalnog prava,
- bitne povrede odredaba parničnog postupka iz ZPP čl. 407 st. 1 tač. {{TAČKA}}

## I. Dozvoljenost revizije

{{Redovna: vrednost pobijanog dela prelazi 40.000 EUR (ZPP čl. 403 st. 3) / revizija je uvek dozvoljena jer je drugostepeni sud preinačio presudu (čl. 403 st. 2 tač. 2) / poseban zakon ...}}

{{Posebna revizija (ZPP čl. 404): pravno pitanje glasi: "...". Ono je od opšteg interesa / potrebno je ujednačiti praksu jer su u istoj pravnoj situaciji donete suprotne odluke: [broj predmeta, sud, datum] i [broj predmeta, sud, datum].}}

## II. Pogrešna primena materijalnog prava

(Po šemi P-N-Z-U, najmanje tri pasusa. Činjenice se u reviziji ne osporavaju i žalbeni navodi se ne ponavljaju.)

{{P: koji propis je drugostepeni sud primenio i kako ga je tumačio (strana, pasus presude).}}

{{N: tekst člana iz get_law_article; zašto na činjenice koje su utvrdili nižestepeni sudovi treba primeniti drugi propis ili isti propis drugačije; po potrebi stav Vrhovnog suda/VKS sa brojem predmeta i datumom.}}

{{Z i U: pravilna primena prava i odluka do koje vodi.}}

## III. Bitna povreda odredaba parničnog postupka

{{Samo povrede iz ZPP čl. 407 st. 1, po šemi P-N-Z-U; izostavi odeljak ako ih nema}}

Predlaže da Vrhovni sud reviziju **USVOJI** i presude nižestepenih sudova **PREINAČI** tako što će {{ŠTA}}, odnosno da ih **UKINE** i predmet vrati na ponovno suđenje, i obaveže {{PROTIVNU_STRANKU}} da naknadi troškove postupka, uključujući troškove sastava revizije.

U {{MESTO}}, dana {{DATUM}}

&nbsp;&nbsp;&nbsp;&nbsp;Punomoćnik
&nbsp;&nbsp;&nbsp;&nbsp;{{ADVOKAT}}, advokat
&nbsp;&nbsp;&nbsp;&nbsp;\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_

**Prilozi:** punomoćje; dokaz o uplati takse na reviziju.
