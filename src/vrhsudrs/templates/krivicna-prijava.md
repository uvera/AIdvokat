+++
id = "krivicna-prijava"
naziv = "Krivična prijava"
oblast = "krivica"
opis = "Prijava krivičnog dela koje se goni po službenoj dužnosti, upućena nadležnom javnom tužilaštvu."
pravni_osnov = ["ZKP:280", "ZKP:281", "ZKP:252"]
pretraga_prakse = "biće krivičnog dela umišljaj"
rokovi = [
  "Nema roka za podnošenje, ali proveri zastarelost krivičnog gonjenja (KZ).",
  "Ako javni tužilac u roku od 6 meseci od prijema prijave oštećenog ne podnese optužni predlog niti obavesti o odbacivanju, oštećeni ima prava iz ZKP čl. 51 (za dela iz skraćenog postupka, ZKP čl. 499 st. 3).",
]
napomene = [
  "Podnosi se nadležnom javnom tužiocu (osnovno/više/posebna tužilaštva po težini dela); ako se preda policiji ili nenadležnom organu, oni je prosleđuju (ZKP čl. 281).",
  "Za dela koja se gone po privatnoj tužbi ne podnosi se krivična prijava, već privatna tužba (šablon 'privatna-krivicna-tuzba').",
  "Za dela koja se gone po predlogu oštećenog, u prijavi izričito navedi da je to i predlog za krivično gonjenje.",
  "Pravna kvalifikacija nije obavezna, ali je korisna: navedi član KZ kako ga vraća get_law_article. Tužilac nije vezan kvalifikacijom.",
  "Navedi sve poznate dokaze (ZKP čl. 280 st. 3); lažno prijavljivanje je krivično delo — činjenice iznosi tačno, bez preuveličavanja.",
  "Oštećeni može u prijavi istaći imovinskopravni zahtev (ZKP čl. 252).",
]

[[polja]]
ime = "tuzilastvo"
opis = "Osnovno/više javno tužilaštvo u ... (prema mestu izvršenja i težini dela)"
obavezno = true

[[polja]]
ime = "podnosilac"
opis = "Ime, adresa, JMBG, kontakt"
obavezno = true

[[polja]]
ime = "osumnjiceni"
opis = "Ime i podaci ako su poznati, inače NN lice"
obavezno = true

[[polja]]
ime = "dogadjaj"
opis = "Kada, gde, kako; šta je tačno učinjeno"
obavezno = true

[[polja]]
ime = "dokazi"
opis = "Isprave, svedoci, snimci, prepiska"
obavezno = true
+++
{{NAZIV_JAVNOG_TUŽILAŠTVA}}
{{ADRESA}}

**PODNOSILAC PRIJAVE / OŠTEĆENI:** {{PODNOSILAC}}, iz {{ADRESA}}, JMBG {{JMBG}}, tel. {{TELEFON}}
**OSUMNJIČENI:** {{OSUMNJICENI — ime, prezime, adresa, JMBG ako su poznati / NN lice}}

# K R I V I Č N A   P R I J A V A

zbog postojanja osnova sumnje da je osumnjičeni izvršio krivično delo {{NAZIV_DELA}} iz člana {{ČLAN}} Krivičnog zakonika.

## I. Opis događaja

Dana {{DATUM}}, oko {{VREME}} časova, u {{MESTO}}, osumnjičeni je, svestan svog dela i hteći njegovo izvršenje, {{ZAKONSKI OPIS — npr. lako telesno povredio oštećenog}} tako što je {{RADNJA — šta je tačno učinio, prema kome, kojim sredstvom}}, čime je {{POSLEDICA}}.

{{Posledica: šteta, povreda, iznos protivpravne imovinske koristi}}

## II. Dokazi

1. {{ISPRAVA}} — u prilogu
2. Saslušanje svedoka {{SVEDOK}}, iz {{ADRESA}}, koji je {{šta je video/zna}}
3. {{SNIMAK / VEŠTAČENJE / IZVEŠTAJ}}

Predlaže se da se preduzmu mere radi obezbeđenja tragova i dokaza: {{npr. pribavljanje video zapisa sa kamera objekta ... pre brisanja}}.

## III. Pravna kvalifikacija

Opisanim radnjama osumnjičeni je ostvario obeležja krivičnog dela {{NAZIV_DELA}} iz člana {{ČLAN}} KZ:
> {{TEKST ČLANA iz get_law_article}}

(Obavezno: za SVAKO obeležje dela poseban pasus — obeležje iz člana → koja činjenica iz opisa ga ispunjava → dokaz.)

{{1. Radnja izvršenja: zakon traži „...”; osumnjičeni je ... ; dokaz: ...}}

{{2. Posledica (ako je obeležje dela): ...; dokaz: ...}}

{{3. Umišljaj: osumnjičeni je bio svestan ... i hteo ... , što proizlazi iz ... (način izvršenja, ranije pretnje, poruke).}}

{{4. Kvalifikatorna okolnost (ako postoji — teža povreda, iznos štete, svojstvo lica): ...}}

## IV. Imovinskopravni zahtev

{{Oštećeni ističe imovinskopravni zahtev u iznosu od ... dinara (ZKP čl. 252) / zadržava pravo da ga istakne kasnije.}}

{{Za dela koja se gone po predlogu: Ova prijava ima i značaj predloga za krivično gonjenje.}}

Podnosilac predlaže da javni tužilac preduzme mere iz svoje nadležnosti radi krivičnog gonjenja osumnjičenog.

U {{MESTO}}, dana {{DATUM}}

&nbsp;&nbsp;&nbsp;&nbsp;Podnosilac prijave
&nbsp;&nbsp;&nbsp;&nbsp;\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_
