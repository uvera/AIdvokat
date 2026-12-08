+++
id = "zahtev-zastita-zakonitosti"
naziv = "Zahtev za zaštitu zakonitosti (krivica)"
oblast = "krivica"
opis = "Vanredni pravni lek protiv pravnosnažne krivične odluke; odlučuje Vrhovni sud (Kzz predmeti)."
pravni_osnov = ["ZKP:482", "ZKP:483", "ZKP:484", "ZKP:485", "ZKP:486", "ZKP:487"]
pretraga_prakse = "zahtev za zaštitu zakonitosti odbačen nije od značaja za pravilnu ili ujednačenu primenu prava"
rokovi = [
  "30 dana od dostavljanja pravnosnažne odluke, za povrede iz ZKP čl. 485 st. 4, pod uslovom da je korišćen redovni pravni lek (ZKP čl. 485 st. 4).",
  "3 meseca od dostavljanja odluke Ustavnog suda ili ESLJP, za razloge iz čl. 485 st. 1 tač. 2 i 3 (ZKP čl. 485 st. 3).",
]
napomene = [
  "Okrivljeni zahtev podnosi ISKLJUČIVO preko branioca (ZKP čl. 483 st. 3).",
  "Okrivljeni može da se poziva samo na povrede taksativno navedene u ZKP čl. 485 st. 4 (čl. 74, čl. 438 st. 1 tač. 1, 4 i 7–10 i st. 2 tač. 1, čl. 439 tač. 1–3, čl. 441 st. 3–4). Navedi tačnu odredbu — u suprotnom zahtev se odbacuje kao nedozvoljen (ZKP čl. 487).",
  "Pogrešno utvrđeno činjenično stanje NIJE razlog za ZZZ. Ne prepisuj žalbu — Vrhovni sud takve zahteve odbacuje.",
  "Tekst ZKP pominje 'Vrhovni kasacioni sud'; od 1.1.2024. odlučuje Vrhovni sud. U podnesku piši: Vrhovni sud.",
  "Vrhovni sud može odbaciti zahtev zbog povrede zakona ako pitanje nije od značaja za pravilnu ili ujednačenu primenu prava (ZKP čl. 486 st. 2) — obrazloži značaj i navedi Kzz odluke (search_case_law sa registrant='Кзз').",
  "Za razloge iz čl. 485 st. 1 tač. 2 i 3 obavezno priloži odluku Ustavnog suda/ESLJP (ZKP čl. 484).",
]

[[polja]]
ime = "odluke"
opis = "Prvostepena i drugostepena odluka: sud, broj, datum; datum dostavljanja pravnosnažne"
obavezno = true

[[polja]]
ime = "branilac"
opis = "Advokat (obavezno za okrivljenog)"
obavezno = true

[[polja]]
ime = "povrede"
opis = "Tačna odredba iz ZKP čl. 485 st. 4 i u čemu se povreda sastoji"
obavezno = true
+++
VRHOVNOM SUDU
Beograd
preko
{{PRVOSTEPENI_SUD}}
Posl. br. {{BROJ_PREDMETA}}

# ZAHTEV ZA ZAŠTITU ZAKONITOSTI

branioca okrivljenog {{OKRIVLJENI}}, advokata {{ADVOKAT}} iz {{MESTO}}, protiv pravnosnažne presude {{PRVOSTEPENI_SUD}} posl. br. {{BROJ_PRVOSTEPENE}} od {{DATUM_PRVOSTEPENE}} i presude {{DRUGOSTEPENI_SUD}} posl. br. {{BROJ_DRUGOSTEPENE}} od {{DATUM_DRUGOSTEPENE}}, koja je okrivljenom dostavljena {{DATUM_DOSTAVLJANJA}}.

Zahtev se podnosi zbog povrede zakona iz ZKP čl. 485 st. 1 tač. 1, i to:
- {{npr. bitne povrede odredaba krivičnog postupka iz čl. 438 st. 1 tač. ... ZKP}}
- {{povrede krivičnog zakona iz čl. 439 tač. ... ZKP}}

Okrivljeni je protiv prvostepene presude koristio redovni pravni lek (žalbu), te je zahtev blagovremen i dozvoljen (ZKP čl. 485 st. 4).

## O b r a z l o ž e nj e

### 1. {{Naziv povrede — npr. Povreda iz čl. 438 st. 1 tač. ... ZKP}}

(Po šemi P-N-Z-U, najmanje tri pasusa. Samo nabrajanje članova = odbačaj.)

{{P: šta su sudovi utvrdili ili odlučili i gde (presuda, strana, pasus).}}

{{N: tekst odredbe iz get_law_article; zašto postupanje suda ispunjava uslove te povrede; šta stoji u spisima.}}

{{Z i U: kako je sud morao da postupi i kakvu bi odluku tada doneo.}}

### 2. Značaj za pravilnu i ujednačenu primenu prava (ZKP čl. 486 st. 2)

{{Zašto je pitanje od značaja; suprotne ili usklađene odluke Vrhovnog suda — broj Kzz predmeta i datum}}

Predlaže da Vrhovni sud zahtev **USVOJI** i utvrdi da je pobijanim presudama povređen zakon u korist/na štetu okrivljenog, te da pobijane presude **UKINE** i predmet vrati na ponovno odlučivanje / **PREINAČI** tako što će {{ŠTA}}.

U {{MESTO}}, dana {{DATUM}}

&nbsp;&nbsp;&nbsp;&nbsp;Branilac okrivljenog
&nbsp;&nbsp;&nbsp;&nbsp;{{ADVOKAT}}, advokat
&nbsp;&nbsp;&nbsp;&nbsp;\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_

**Prilozi:** punomoćje; prepis pobijanih presuda; {{odluka Ustavnog suda/ESLJP ako je razlog iz čl. 485 st. 1 tač. 2 ili 3}}.
