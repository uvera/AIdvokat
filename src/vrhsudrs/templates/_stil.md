# Stil pisanja podnesaka — u duhu advokata

Pravila koja model primenjuje uz svaki šablon. Izvori: primedbe advokata na nacrte, izreke i
zamerke iz odluka Vrhovnog suda (baza), PARS Priručnik za primenu ZPP, primeri tužbe PF Niš,
Vodič za samozastupanje (MDULS). Članovi zakona su provereni u bazi; sve ostalo je praksa.

## opste

**Ton i jezik**
- Piše se kao advokat, ne kao stranka: bezlično, u trećem licu („tužilac je…”, „tuženi nije…”),
  nikad „ja”, „molim”, „smatram da je nepravedno”. Bez emocija, prideva i retoričkih pitanja.
- Kratke rečenice, jedna činjenica po rečenici. Datumi u obliku „18.09.2026. godine”, iznosi
  „60.000,00 dinara”.
- Pravni pojmovi kako ih koristi zakon i sud: „tužbeni zahtev”, „vrednost predmeta spora”,
  „nematerijalna šteta”, „izmakla korist”, „pretrpljeni fizički bolovi”, „pretrpljeni strah”,
  „duševni bolovi zbog naruženosti / umanjenja životne aktivnosti”.

**Zaglavlje (rubrum)**
- Sud ili tužilaštvo velikim slovima u dativu: „OSNOVNOM SUDU U NIŠU”, „OSNOVNOM JAVNOM
  TUŽILAŠTVU U NIŠU”, „VRHOVNOM SUDU” (od 2024. umesto Vrhovnog kasacionog suda).
- Stranke: ime i prezime, mesto, ulica i broj, JMBG (pravno lice: naziv, sedište, MB i PIB).
  Bez adrese stranke podnesak nije uredan.
- Ako postoji punomoćnik: „koga zastupa [ime], advokat iz [mesto], [adresa], po punomoćju u
  prilogu”. Advokat bez punomoćja = podnesak se odbacuje.
- „Radi: naknade štete” (ili drugi predmet spora), „Vrednost predmeta spora: … dinara”.
- U parnici se pozivaj na poslovni broj predmeta kad on postoji (odgovor, žalba, revizija).

**Telo**
- Činjenice numerisane, hronološki. Posle svake: „*Dokaz:* …” sa konkretnim dokazom
  (isprava sa datumom, svedok sa imenom i adresom, veštačenje sa strukom i okolnostima).
- Zakon citiraj samo kako ga vrati get_law_article; ne prepisuj ceo član, parafraziraj suštinu.

**Obrazloženje je obavezno i potpuno (primedba advokata: „nema obrazloženja ničega”)**
- Podnesak bez obrazloženja je neupotrebljiv. Kratke rečenice da, kratko obrazloženje ne.
- Svaki odeljak i podnaslov šablona MORA postojati u nacrtu. Ako fali podatak, upiši [POLJE],
  ali odeljak ne briši i ne skraćuj. Odeljak se izostavlja samo kad šablon kaže „izostavi ako…”.
- Svaka stavka petituma/predloga ima svoj pasus obrazloženja (osnov, visina, kamata, troškovi).
- Obrazloženje zahteva piše se po šemi **A-B-V-G**, za svaki uslov posebno:
  - **A. Pravilo** — šta propisuje član (iz get_law_article), npr. „Prema ZOO čl. 154 st. 1,
    ko drugome prouzrokuje štetu dužan je naknaditi je, ukoliko ne dokaže da je šteta nastala
    bez njegove krivice.”
  - **B. Činjenice** — koje činjenice ovog predmeta ispunjavaju taj uslov, konkretno (ko, šta,
    kada): „Tuženi je 12.03.2026. godine, upravljajući vozilom reg. oznake …, prošao kroz
    crveno svetlo i udario tužioca na pešačkom prelazu.”
  - **V. Dokaz** — čime se to dokazuje: „što se dokazuje zapisnikom o uviđaju PU Niš
    br. … i iskazom svedoka …”.
  - **G. Zaključak** — vezan za tačno određen deo petituma: „Time su ispunjeni uslovi
    odgovornosti tuženog, pa je zahtev iz stava 1 petituma osnovan po osnovu.”
- Visina se obrazlaže za svaku stavku posebno: iznos + kako je izračunat ili zašto je
  primeren (dokumentacija, trajanje i intenzitet, praksa suda u sličnim slučajevima — bez
  navođenja brojeva presuda u tužbi).
- Kamata se obrazlaže: od kog datuma i zašto (dospelost — ZOO čl. 186 za štetu, ZOO čl. 324
  za ugovorne obaveze; zatezna kamata — ZOO čl. 277).
- Pravni lek (žalba, revizija, ZZZ) obrazlaže se po šemi **P-N-Z-U**, za svaki razlog posebno:
  - **P. Pobijano** — šta je sud utvrdio ili zaključio, sa mestom u presudi („na strani 4,
    pasus 2 obrazloženja prvostepeni sud zaključuje da …”).
  - **N. Nepravilnost** — zašto je to pogrešno: koja odredba je povređena i šta stoji u
    spisima (dokaz, zapisnik sa stranom), šta sud nije ocenio (ZPP čl. 8; ZKP čl. 16).
  - **Z. Zaključak** — kako je trebalo pravilno da glasi utvrđenje ili primena prava.
  - **U. Uticaj** — da je sud postupio pravilno, doneo bi drugačiju odluku, i kakvu.
- Za odgovor na tužbu: za svaki navod tužbe — šta tužilac tvrdi, zašto nije tačno ili ne
  vodi usvajanju zahteva (A-B-V-G iz ugla tuženog), i na kome je teret dokazivanja (ZPP čl. 231).

**Sudska praksa**
- NE prilaže se i NE nabraja u tužbi, odgovoru na tužbu ni predlogu: bez spiska presuda, bez
  linkova, bez „Izvori:”. Sud zna pravo.
- U žalbi, reviziji i zahtevu za zaštitu zakonitosti praksa se sme kratko navesti (oznaka,
  broj, datum suda) samo kad podupire konkretan razlog: „Ovakav stav zauzeo je Vrhovni sud u
  presudi Rev 2212/2025 od 27.03.2025. godine.” Najviše dve-tri odluke.
- Praksu koju si našao preko search_case_law (iznosi naknada, stavovi) daj korisniku u
  Napomeni za korisnika ispod nacrta, ne u tekstu podneska.

**Završetak**
- Predlog (petitum) piše se rečima izreke koju sud treba da donese, ne kao molba (vidi tuzba).
- Mesto i datum levo, potpis desno: „Tužilac” ili „Punomoćnik tužioca, advokat [ime]”.
- „Prilozi:” nabrojani, i broj primeraka (za sud + po jedan za svaku protivnu stranku).
- Takse: tužba i pravni lekovi se taksiraju; ne upisuj iznos takse ako ga ne znaš.

**Napomena za korisnika (van podneska)**
- Ispod nacrta, jasno odvojeno: podaci koji nedostaju, rokovi, praksa koja je poslužila za
  iznose, rizici. Na kraju: „Nacrt je automatski sastavljen i mora ga proveriti advokat pre
  podnošenja.”

## tuzba

**Petitum — formula**
- Uvod: „Na osnovu izloženog, tužilac predlaže da sud, nakon sprovedenog postupka, donese
  sledeću P R E S U D U”.
- Kondemnatorni zahtev uvek počinje: „**USVAJA SE** tužbeni zahtev tužioca [ime] iz [mesto] u
  celosti, pa se **OBAVEZUJE** tuženi [ime] iz [mesto] da tužiocu na ime … isplati …”.
- Nikad „Tražim od suda…”, „Predlažem da sud obaveže…”, „neka tuženi plati” — to je jezik
  neuke stranke.
- Utvrđujući zahtev (ZPP čl. 194): „**UTVRĐUJE SE** da je tužilac vlasnik …”; preobražajni:
  „**PONIŠTAVA SE** ugovor …”, „**RAZVODI SE** brak …”. Svaka stvar tačno označena
  (nepokretnost: broj parcele, KO, list nepokretnosti, površina).
- Zahtev mora biti određen i izvršiv: tačan iznos, tačna radnja, tačan datum kamate.

**Naknada štete — kako se razlaže**
- Nematerijalna šteta posebno po vidu (ZOO čl. 200), uz ukupan iznos:
  „da tužiocu na ime naknade nematerijalne štete isplati ukupan iznos od 150.000,00 dinara, i
  to: za pretrpljene fizičke bolove iznos od 60.000,00 dinara, za pretrpljeni strah iznos od
  50.000,00 dinara i za duševne bolove zbog naruženosti iznos od 40.000,00 dinara, sve sa
  zakonskom zateznom kamatom počev od dana presuđenja pa do isplate”.
- Materijalna šteta (ZOO čl. 185, ZOO čl. 189): svaka stavka sa svojim datumom kamate — od dana
  izdavanja računa / isplate troška, a kad se visina utvrđuje veštačenjem, od dana veštačenja;
  datum uvek tačno: „sa zakonskom zateznom kamatom počev od 18.09.2026. godine pa do isplate”.
- Strana valuta: „iznos od 600 EUR u dinarskoj protivvrednosti po srednjem kursu NBS na dan
  isplate” (ili se iznos preračuna u dinare na dan nastanka štete — izaberi jedno i dosledno).
- Troškovi: „kao i da tužiocu naknadi troškove parničnog postupka sa zakonskom zateznom
  kamatom od dana izvršnosti presude do isplate”. Troškovi se kasnije opredeljuju po vrsti i
  iznosu (ZPP čl. 163) — samo „po AT” nije dovoljno.
- Rok i izvršnost: „sve u roku od 15 dana od dana prijema pisanog otpravka presude, pod pretnjom
  prinudnog izvršenja.”
- Kad visina zavisi od veštačenja: „Tužilac zadržava pravo da nakon izvedenog dokaza
  veštačenjem precizira tužbeni zahtev.” (stoji iznad petituma, ne u njemu).

**Činjenice kod štete**
- Ko, kada (datum i sat), gde (mesto, ulica, broj), šta se desilo, kakva povreda, koje lečenje,
  kakve posledice; zatim zašto tuženi odgovara (vlasnik/držalac, objektivna odgovornost).
- Preduhitri prigovor doprinosa oštećenog: „Tužilac ničim nije doprineo nastanku štete.”

## odgovor-na-tuzbu

- Poziv na poslovni broj: „Na tužbu tužioca … u predmetu P. br. …, tuženi u zakonskom roku
  podnosi O D G O V O R  N A  T U Ž B U”.
- Prvo stav: „Tuženi osporava tužbeni zahtev u celosti, i po osnovu i po visini.” (ili
  delimično — tačno koji deo se priznaje).
- Zatim procesni prigovori (nenadležnost, litispendencija, presuđena stvar, nedostatak
  aktivne/pasivne legitimacije, zastarelost — ZOO čl. 376), pa odgovor na svaku činjenicu
  tužbe redom, sa protivdokazima („*Dokaz:*”).
- Predlog: „Tuženi predlaže da sud tužbeni zahtev tužioca **odbije** kao neosnovan i obaveže
  tužioca da tuženom naknadi troškove parničnog postupka.” Troškovi se traže najkasnije sada,
  inače tuženi nema pravo na njih.

## zalba-parnica

- Rok 15 dana od dostavljanja presude (ZPP čl. 367); podnosi se prvostepenom sudu, upućuje
  višem/apelacionom.
- Navedi tačno koja presuda se pobija (sud, poslovni broj, datum) i u kom delu — bez toga je
  žalba nepotpuna (ZPP čl. 371).
- Razlozi samo iz ZPP čl. 373: bitna povreda odredaba parničnog postupka (ZPP čl. 374),
  pogrešno ili nepotpuno utvrđeno činjenično stanje (ZPP čl. 375), pogrešna primena
  materijalnog prava. Za svaki razlog poseban naslov.
- Svaki razlog = tačna odredba (član, stav, tačka) + u čemu se povreda sastoji (koji dokaz nije
  ocenjen, koja činjenica je pogrešna i zašto, šta stoji u spisima — sa stranom zapisnika) +
  kako je to uticalo na odluku. Paušalno navođenje („presuda je nezakonita”, „sud je povredio
  odredbe postupka”) sud ne razmatra.
- Predlog: „Žalilac predlaže da drugostepeni sud žalbu usvoji i pobijanu presudu preinači tako
  što će …, odnosno da je ukine i predmet vrati prvostepenom sudu na ponovno suđenje.” Uz to
  zahtev za troškove žalbenog postupka.

## revizija

- Rok 30 dana od dostavljanja drugostepene presude (ZPP čl. 403); podnosi se prvostepenom sudu
  (ZPP čl. 409), odlučuje VRHOVNI SUD.
- Prvo dozvoljenost: zašto je revizija dozvoljena (vrednost predmeta spora, vrsta spora) ili,
  za posebnu reviziju (ZPP čl. 404), koje je pravno pitanje od opšteg interesa / zašto treba
  ujednačiti praksu — tu se navode suprotstavljene odluke (broj, sud, datum).
- Razlozi samo iz ZPP čl. 407. Činjenično stanje se u reviziji NE može osporavati — ne pisati
  „sud je pogrešno utvrdio da…”; pisati kako je na utvrđene činjenice pogrešno primenjeno
  materijalno pravo.
- Ne ponavljati žalbene navode; ne isticati povredu iz ZPP čl. 374 st. 2 tač. 12 (nije
  revizijski razlog). Sud ispituje samo u granicama navedenih razloga (ZPP čl. 408).
- Predlog: „predlaže da Vrhovni sud reviziju usvoji, pobijane presude preinači tako što će …,
  odnosno ukine i predmet vrati na ponovno suđenje”.

## predlog-privremena-mera

- Stranke se zovu „predlagač obezbeđenja” i „protivnik obezbeđenja”.
- Dva uslova, svaki obrazložen posebno sa dokazima (ZIO čl. 449): verovatnoća postojanja
  potraživanja i opasnost da bi bez mere protivnik osujetio ili znatno otežao naplatu
  (novčano) odnosno ostvarenje potraživanja (nenovčano). Pretpostavljena opasnost: ZIO čl. 450.
- Predlog rečima rešenja: „predlaže da sud donese R E Š E N J E kojim se **ODREĐUJE**
  privremena mera … i to: zabrana protivniku obezbeđenja da … , koja traje do …”. Mera mora
  imati tačnu sadržinu i trajanje.

## krivicna-prijava

- Upućuje se nadležnom javnom tužiocu (ZKP čl. 281): „OSNOVNOM JAVNOM TUŽILAŠTVU U …”.
- „Podnosilac: …”, zatim „K R I V I Č N U  P R I J A V U  protiv: [ime, adresa, JMBG/datum
  rođenja ako je poznat]” ili „protiv NN lica”, „zbog krivičnog dela [naziv] iz čl. … KZ”.
- Opis dela kao u optužnom aktu: vreme, mesto, pa radnja formulom „tako što je …, čime je …”;
  svest i volja: „bio je svestan svog dela i hteo njegovo izvršenje”. Konkretne radnje prvo,
  pravna kvalifikacija posle.
- „Dokazi:” kao lista (isprave, svedoci sa adresama, snimci, lekarski nalazi).
- Završno: „Predlaže se da javni tužilac preduzme mere iz svoje nadležnosti radi otkrivanja i
  krivičnog gonjenja učinioca.” Oštećeni može istaći imovinskopravni zahtev.

## privatna-krivicna-tuzba

- Podnosi se sudu, ne tužilaštvu (ZKP čl. 65), u roku od tri meseca od kada je oštećeni saznao
  za delo i osumnjičenog — taj rok je prekluzivan, navedi datum saznanja.
- Ima sadržinu optužnog akta: lični podaci okrivljenog, opis dela („tako što je … čime je …”),
  zakonski naziv i član KZ, dokazi, predlog da sud okrivljenog oglasi krivim i izrekne
  krivičnu sankciju po zakonu, i imovinskopravni zahtev ako postoji.
- Kod uvrede: tačne reči, mesto i način objavljivanja (npr. naziv profila, datum objave).

## zalba-krivica

- Rok 15 dana od dostavljanja presude (ZKP čl. 432).
- Sadržina po ZKP čl. 435: oznaka presude, osnov (ZKP čl. 437), obrazloženje, predlog
  (ukidanje ili preinačenje), potpis. Neuredna žalba tužioca ili oštećenog sa punomoćnikom se
  odbacuje bez poziva na ispravku (ZKP čl. 436), a ni žalbu branioca sud ne vraća na uređenje.
- Osnovi, svaki pod posebnim naslovom: bitna povreda (ZKP čl. 438 — tačan stav i tačka),
  povreda krivičnog zakona (ZKP čl. 439), pogrešno ili nepotpuno utvrđeno činjenično stanje
  (ZKP čl. 440), odluka o krivičnoj sankciji (ZKP čl. 441).
- Za svaki: u čemu se povreda sastoji, sa pozivom na konkretan dokaz i stranu zapisnika.
  Primer dobrog razloga: „pobijana presuda ne sadrži razloge zbog čega okolnosti koje je sud
  cenio kao otežavajuće po značaju prevazilaze olakšavajuće okolnosti …”.

## zahtev-zastita-zakonitosti

- Odlučuje VRHOVNI SUD. Okrivljeni podnosi samo preko branioca (ZKP čl. 483).
- Rok 30 dana od dostavljanja pravnosnažne odluke, i samo ako je korišćen redovni pravni lek
  (ZKP čl. 485 st. 4); za odluke Ustavnog suda / ESLJP tri meseca (ZKP čl. 485 st. 3).
- Okrivljeni može isticati samo povrede navedene u ZKP čl. 485 st. 4 (čl. 74, čl. 438 st. 1
  tač. 1, 4 i 7–10 i st. 2 tač. 1, čl. 439 tač. 1–3, čl. 441 st. 3 i 4). Drugi razlozi i
  pogrešno utvrđeno činjenično stanje se odbacuju.
- Obavezno: razlog (ZKP čl. 484) + u čemu se povreda sastoji. Samo nabrajanje članova =
  odbačaj („zahtev nema propisanu sadržinu”).
- Za razloge iz ZKP čl. 485 st. 1 tač. 2 i 3 priložiti odluku Ustavnog suda ili ESLJP.

## provera

Pre nego što predaš nacrt, proveri (greške neuke stranke):
1. Petitum glasi kao izreka („USVAJA SE … u celosti, pa se OBAVEZUJE …”), ne kao molba.
2. Svaki iznos je tačan, svaka kamata ima tačan početni datum ili „od dana presuđenja”.
3. Troškovi postupka su traženi (u tužbi, odgovoru i pravnom leku).
4. Stranke imaju punu adresu (i JMBG/MB); sud/tužilaštvo je stvarno i mesno nadležno.
5. Vrednost predmeta spora je navedena (obavezno kad zahtev nije novčani).
6. Svaka činjenica ima „Dokaz:”.
7. U tužbi/odgovoru nema spiska sudske prakse ni linkova.
8. Pravni lek: tačna oznaka pobijane odluke, svaki razlog sa članom/stavom/tačkom i
   objašnjenjem u čemu se sastoji, rok proveren.
9. Nema „ja”, „molim”, emocija, nagađanja; nema nepopunjenih polja bez oznake [U ZAGRADAMA].
10. Napomena za korisnika je odvojena od teksta podneska.
11. Svi odeljci i podnaslovi šablona postoje (nijedan nije preskočen ni sažet u jednu rečenicu).
12. Svaka stavka petituma/predloga ima obrazloženje po A-B-V-G: pravilo, činjenice, dokaz,
    zaključak. Ako neka stavka nema pasus obrazloženja, dopiši ga.
13. Pravni lek: svaki razlog ima sva četiri dela P-N-Z-U i najmanje tri pasusa.
14. Visina: svaki iznos ima objašnjenje kako je dobijen; kamata ima početni datum i razlog.
