+++
id = "zalba-krivica"
naziv = "Žalba na prvostepenu krivičnu presudu"
oblast = "krivica"
opis = "Žalba okrivljenog/branioca, oštećenog ili privatnog tužioca protiv prvostepene krivične presude."
pravni_osnov = ["ZKP:432", "ZKP:433", "ZKP:435", "ZKP:437", "ZKP:438"]
pretraga_prakse = "žalba bitna povreda odredaba krivičnog postupka izreka nerazumljiva protivrečna razlozima"
rokovi = [
  "15 dana od dostavljanja prepisa presude (ZKP čl. 432 st. 1).",
  "U naročito složenim predmetima rok se može produžiti za još najviše 15 dana — zahtev se stavlja ODMAH po objavljivanju presude (ZKP čl. 432 st. 2–3).",
]
napomene = [
  "Obavezni elementi (ZKP čl. 435): oznaka presude, osnov žalbe (čl. 437), obrazloženje, predlog da se presuda ukine ili preinači, potpis.",
  "Oštećeni može žalbu izjaviti samo zbog odluke o troškovima i imovinskopravnom zahtevu, osim ako je tužilac preuzeo gonjenje od oštećenog kao tužioca (ZKP čl. 433 st. 4).",
  "U korist optuženog žalbu mogu izjaviti i članovi porodice navedeni u ZKP čl. 433 st. 2.",
  "Bitne povrede iz ZKP čl. 438 st. 1 su apsolutne — navedi tačnu tačku. Za relativne povrede (st. 2) objasni uticaj na zakonitost presude.",
  "Kod pogrešno utvrđenog činjeničnog stanja ukaži na konkretne dokaze i kako ih je sud pogrešno ocenio, sa navođenjem strana zapisnika.",
]

[[polja]]
ime = "presuda"
opis = "Sud, broj (npr. K 123/2026), datum presude i dostavljanja"
obavezno = true

[[polja]]
ime = "zalilac"
opis = "Okrivljeni preko branioca / oštećeni / privatni tužilac"
obavezno = true

[[polja]]
ime = "osnovi"
opis = "Koji osnovi iz ZKP čl. 437 i konkretne greške"
obavezno = true

[[polja]]
ime = "predlog"
opis = "Ukidanje ili preinačenje — u kom pravcu (oslobađanje, blaža kazna...)"
obavezno = true
+++
{{APELACIONI_SUD / VIŠI_SUD}}
preko
{{PRVOSTEPENI_SUD}}
Posl. br. {{BROJ_PREDMETA}}

# Ž A L B A

{{okrivljenog {{IME}} preko branioca {{ADVOKAT}}, advokata iz {{MESTO}} / oštećenog / privatnog tužioca}} protiv presude {{PRVOSTEPENI_SUD}} posl. br. {{BROJ_PREDMETA}} od {{DATUM_PRESUDE}}, dostavljene {{DATUM_DOSTAVLJANJA}}.

Presuda se pobija zbog (ZKP čl. 437):
1. bitne povrede odredaba krivičnog postupka,
2. povrede krivičnog zakona,
3. pogrešno i nepotpuno utvrđenog činjeničnog stanja,
4. odluke o krivičnoj sankciji

(zadrži samo osnove koje obrazlažeš; za svaki tačan član, stav i tačku ZKP i u čemu se povreda sastoji).

## O b r a z l o ž e nj e

(Svaki osnov po šemi P-N-Z-U, najmanje tri pasusa: P — šta je sud utvrdio/zaključio i gde u presudi; N — zašto je to pogrešno, sa tačnom odredbom i dokazom iz spisa; Z — kako je pravilno; U — kako je to uticalo na presudu.)

### 1. Bitna povreda odredaba krivičnog postupka

{{P: šta stoji u izreci/obrazloženju (strana, pasus).}}

{{N: tačan stav i tačka ZKP čl. 438 (npr. st. 2 tač. 1 — presuda se zasniva na dokazu na kome se po ZKP ne može zasnivati, ZKP čl. 84; st. 1 tač. 11 — izreka je nerazumljiva; st. 2 tač. 2 — izreka je protivrečna sama sebi ili razlozima, ili presuda nema razloga o odlučnim činjenicama); u čemu se tačno povreda sastoji.}}

{{Z i U: bez tog dokaza / uz jasne razloge sud ne bi mogao da zaključi da ...}}

### 2. Povreda krivičnog zakona

{{P: kako je sud pravno kvalifikovao delo.}}

{{N: tekst člana KZ iz get_law_article; koje obeležje dela nije ostvareno utvrđenim činjenicama, ili zašto je trebalo primeniti blaži zakon / drugu kvalifikaciju (ZKP čl. 439 tač. ...).}}

{{Z i U: pravilna kvalifikacija i posledica (oslobađanje, blaže delo).}}

### 3. Pogrešno i nepotpuno utvrđeno činjenično stanje

{{P: koju odlučnu činjenicu je sud utvrdio i na osnovu kog dokaza.}}

{{N: koji dokaz to opovrgava (zapisnik sa glavnog pretresa od ..., strana ...; nalaz veštaka; snimak), zašto je ocena dokaza protivna ZKP čl. 16 st. 2 i 3 (sud nije sa jednakom pažnjom utvrdio činjenice u korist okrivljenog), koji predloženi dokaz sud nije izveo i zašto je bio bitan; primena načela in dubio pro reo (ZKP čl. 16 st. 5).}}

{{Z i U: pravilno utvrđenje i odluka do koje vodi.}}

### 4. Odluka o krivičnoj sankciji

{{P: koje olakšavajuće i otežavajuće okolnosti je sud uzeo u obzir i koju kaznu izrekao.}}

{{N: okolnosti iz KZ čl. 54 koje sud nije cenio ili je pogrešno cenio (porodične prilike, raniji život, držanje posle dela, protek vremena); zašto otežavajuće ne pretežu; mogućnost ublažavanja.}}

{{Z i U: koja vrsta i visina sankcije bi bila pravilna i zašto se svrha kažnjavanja postiže i njome.}}

Sa navedenih razloga predlaže se da drugostepeni sud žalbu **USVOJI**, pobijanu presudu **PREINAČI** tako što će okrivljenog {{osloboditi od optužbe / izreći blažu kaznu}}, odnosno da presudu **UKINE** i predmet vrati prvostepenom sudu na ponovno suđenje.

{{Žalilac zahteva da bude obavešten o sednici veća drugostepenog suda.}}

U {{MESTO}}, dana {{DATUM}}

&nbsp;&nbsp;&nbsp;&nbsp;Branilac okrivljenog, advokat {{ADVOKAT}} (ili: Žalilac)
&nbsp;&nbsp;&nbsp;&nbsp;\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_
