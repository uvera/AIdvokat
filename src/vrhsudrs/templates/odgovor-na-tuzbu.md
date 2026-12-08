+++
id = "odgovor-na-tuzbu"
naziv = "Odgovor na tužbu"
oblast = "parnica"
opis = "Odgovor tuženog na tužbu: procesni prigovori, izjašnjenje o zahtevu, činjenice i dokazi tuženog."
pravni_osnov = ["ZPP:297", "ZPP:298", "ZPP:98"]
pretraga_prakse = "odgovor na tužbu prigovor zastarelosti procesni prigovori"
rokovi = [
  "30 dana od dostavljanja tužbe sa prilozima (ZPP čl. 297 st. 1).",
  "Ako odgovor ne bude podnet u roku, sud može doneti presudu zbog propuštanja (ZPP čl. 350) — rok je kritičan.",
]
napomene = [
  "Procesni prigovori (nenadležnost, litispendencija, presuđena stvar, nedostatak stranačke sposobnosti, nedostatak aktivne/pasivne legitimacije) ističu se u odgovoru (ZPP čl. 298 st. 1).",
  "Ako tuženi osporava zahtev, odgovor mora sadržati činjenice i dokaze tuženog (ZPP čl. 298 st. 2) — gola negacija nije dovoljna.",
  "Prigovor zastarelosti sud ne uzima po službenoj dužnosti; mora se izričito istaći.",
  "Prigovor podeljene odgovornosti i prigovor prebijanja (kompenzacije) navesti odmah.",
  "Tuženi iz inostranstva mora odrediti punomoćnika za prijem pismena (ZPP čl. 298 st. 3).",
]

[[polja]]
ime = "broj_predmeta"
opis = "Poslovni broj predmeta, npr. P 1234/2026"
obavezno = true

[[polja]]
ime = "sud"
opis = "Sud pred kojim se vodi postupak"
obavezno = true

[[polja]]
ime = "stranke"
opis = "Tužilac i tuženi kako su označeni u tužbi"
obavezno = true

[[polja]]
ime = "procesni_prigovori"
opis = "Nenadležnost, legitimacija, presuđena stvar, zastarelost..."
obavezno = false

[[polja]]
ime = "izjasnjenje"
opis = "Da li tuženi priznaje ili osporava zahtev, u celini ili delimično, i zašto"
obavezno = true

[[polja]]
ime = "dokazi"
opis = "Dokazi tuženog"
obavezno = true
+++
{{SUD}}
Posl. br. {{BROJ_PREDMETA}}

**TUŽILAC:** {{TUZILAC}}
**TUŽENI:** {{TUZENI}}, koga zastupa {{PUNOMOCNIK}}, advokat iz {{PUNOMOCNIK_ADRESA}}, po punomoćju u prilogu (izostavi ako nema punomoćnika)

# ODGOVOR NA TUŽBU

Tuženi je tužbu primio dana {{DATUM_PRIJEMA}}, te u zakonskom roku od 30 dana (ZPP čl. 297) podnosi odgovor.

## I. Procesni prigovori

{{npr. Prigovor stvarne/mesne nenadležnosti ...; Prigovor nedostatka pasivne legitimacije ...; Prigovor zastarelosti potraživanja jer ...}}
(Izostavi odeljak ako prigovora nema.)

## II. Izjašnjenje o tužbenom zahtevu

Tuženi **u celosti osporava** tužbeni zahtev, kako po osnovu tako i po visini. / Tuženi **priznaje** zahtev do iznosa od {{IZNOS}}, a u preostalom delu ga osporava.

## III. Činjenični navodi tuženog

1. Netačan je navod tužbe da {{NAVOD_TUZBE}}. Naprotiv, {{STVARNO_STANJE}}.
   *Dokaz:* {{DOKAZ}}

2. {{DALJI_NAVOD}}
   *Dokaz:* {{DOKAZ}}

## IV. Obrazloženje osporavanja

(Obavezno. Za SVAKI deo tužbenog zahteva poseban podnaslov. Bez spiska sudske prakse.)

### 1. Osnov zahteva nije ispunjen

{{Šta tužilac tvrdi kao osnov → koji uslov iz člana zakona (get_law_article) nije ispunjen → koja činjenica to pokazuje → dokaz → zaključak: „zahtev je neosnovan po osnovu”. Teret dokazivanja te činjenice je na tužiocu (ZPP čl. 231).}}

### 2. Visina zahteva je preterana ili nedokazana

{{Za svaki iznos iz tužbe: zašto je previsok ili nedokazan (nema računa, obračun pogrešan, iznos veći od uobičajenog za takav vid štete, doprinos oštećenog — ZOO čl. 192). Izostavi samo ako se osporava isključivo osnov.}}

### 3. Kamata i troškovi

{{Ako kamata teče od pogrešnog datuma — od kog datuma bi tekla i zašto (ZOO čl. 324, ZOO čl. 186). Zahtev tuženog za troškove (ZPP čl. 153).}}

## V. Predlog dokaza

1. {{ISPRAVE}}
2. Saslušanje svedoka {{SVEDOK}}
3. Saslušanje tuženog kao parnične stranke

Na osnovu izloženog, tuženi predlaže da sud donese presudu kojom se tužbeni zahtev tužioca **ODBIJA** kao neosnovan (ili rešenje kojim se tužba **ODBACUJE**, ako je osnovan procesni prigovor) i **OBAVEZUJE** tužilac da tuženom naknadi troškove parničnog postupka sa zakonskom zateznom kamatom od dana izvršnosti presude do isplate.

(Troškove tuženi mora da traži najkasnije u ovom odgovoru.)

U {{MESTO}}, dana {{DATUM}}

&nbsp;&nbsp;&nbsp;&nbsp;Punomoćnik tuženog, advokat {{PUNOMOCNIK}} (ili: Tuženi)
&nbsp;&nbsp;&nbsp;&nbsp;\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_
