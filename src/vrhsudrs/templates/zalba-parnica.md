+++
id = "zalba-parnica"
naziv = "Žalba na prvostepenu presudu (parnica)"
oblast = "parnica"
opis = "Redovan pravni lek protiv prvostepene presude u parničnom postupku."
pravni_osnov = ["ZPP:367", "ZPP:370", "ZPP:372", "ZPP:373", "ZPP:374"]
pretraga_prakse = "žalba bitna povreda odredaba parničnog postupka pogrešno utvrđeno činjenično stanje"
rokovi = [
  "15 dana od dostavljanja prepisa presude (ZPP čl. 367 st. 1).",
  "U meničnim i čekovnim sporovima 8 dana (ZPP čl. 367 st. 1).",
  "U privrednim sporovima i posebnim postupcima (radni, porodični) proveri poseban rok u ZPP/posebnom zakonu.",
]
napomene = [
  "Obavezni elementi: oznaka presude, izjava da se pobija u celini ili delimično, razlog žalbe, potpis (ZPP čl. 370). Bez oznake presude ili potpisa žalba se odbacuje (ZPP čl. 371).",
  "Razlozi (ZPP čl. 373): bitna povreda postupka, pogrešno/nepotpuno utvrđeno činjenično stanje, pogrešna primena materijalnog prava. Za svaki razlog navedi konkretno šta je sud uradio pogrešno.",
  "Nove činjenice i dokazi su dozvoljeni samo ako žalilac učini verovatnim da ih bez svoje krivice nije mogao izneti ranije (ZPP čl. 372 st. 1).",
  "Žalba se podnosi prvostepenom sudu, a o njoj odlučuje drugostepeni (viši/apelacioni) sud.",
  "Presuda zbog propuštanja i zbog izostanka ne može se pobijati zbog činjeničnog stanja (ZPP čl. 373 st. 2).",
]

[[polja]]
ime = "presuda"
opis = "Sud, poslovni broj i datum prvostepene presude; datum dostavljanja"
obavezno = true

[[polja]]
ime = "drugostepeni_sud"
opis = "Viši sud / Apelacioni sud / Privredni apelacioni sud"
obavezno = true

[[polja]]
ime = "obim"
opis = "Pobija se u celini ili koji stav izreke"
obavezno = true

[[polja]]
ime = "razlozi"
opis = "Konkretne greške suda po svakom žalbenom razlogu"
obavezno = true
+++
{{DRUGOSTEPENI_SUD}}
preko
{{PRVOSTEPENI_SUD}}
Posl. br. {{BROJ_PREDMETA}}

**TUŽILAC:** {{TUZILAC}}
**TUŽENI:** {{TUZENI}}

# Ž A L B A

{{tužioca/tuženog}} protiv presude {{PRVOSTEPENI_SUD}} posl. br. {{BROJ_PREDMETA}} od {{DATUM_PRESUDE}}, koja je žaliocu dostavljena {{DATUM_DOSTAVLJANJA}}.

Presuda se pobija **u celini** / **u stavu {{STAV}} izreke**, zbog:
1. bitne povrede odredaba parničnog postupka,
2. pogrešno i nepotpuno utvrđenog činjeničnog stanja,
3. pogrešne primene materijalnog prava

(ZPP čl. 373 — zadrži samo razloge koje stvarno obrazlažeš; za svaki: tačna odredba, u čemu se povreda sastoji i kako je uticala na odluku — paušalni navodi se ne razmatraju).

## O b r a z l o ž e nj e

### 1. Bitna povreda odredaba parničnog postupka

{{Navedi tačku ZPP čl. 374 st. 2 ili relativnu povredu iz st. 1; npr. presuda nema razloga o odlučnim činjenicama, razlozi su protivrečni izreci ...}}

### 2. Pogrešno i nepotpuno utvrđeno činjenično stanje

{{Koje odlučne činjenice je sud pogrešno utvrdio, koje dokaze nije izveo ili je pogrešno ocenio i zašto}}

### 3. Pogrešna primena materijalnog prava

{{Koji propis je sud pogrešno primenio ili nije primenio; tekst člana iz get_law_article; po potrebi jedan do dva stava Vrhovnog suda sa brojem predmeta i datumom, samo ako podupiru ovaj razlog}}

Iz navedenih razloga žalilac predlaže da drugostepeni sud žalbu **USVOJI** i pobijanu presudu **PREINAČI** tako što će {{ŠTA}}, ili da je **UKINE** i predmet vrati prvostepenom sudu na ponovno suđenje, a da obaveže {{PROTIVNU_STRANKU}} da žaliocu naknadi troškove postupka, uključujući troškove sastava ove žalbe.

U {{MESTO}}, dana {{DATUM}}

&nbsp;&nbsp;&nbsp;&nbsp;Punomoćnik {{tužioca/tuženog}}, advokat {{PUNOMOCNIK}} (ili: Žalilac)
&nbsp;&nbsp;&nbsp;&nbsp;\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_
