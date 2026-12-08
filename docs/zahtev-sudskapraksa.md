# Zahtev za pristup portalu sudske prakse (sudskapraksa.sud.rs)

Nacrt zahteva za zvaničan pristup odlukama apelacionih, višh, Upravnog i Privrednog
apelacionog suda. Portal je pretragom zaštićen reCAPTCHA-om. CAPTCHA se ne zaobilazi: rešava je čovek u
browseru, a skripta pristojnim tempom koristi tu sesiju (vidi README, „Portal sudske prakse”).

## Stanje izvora (provereno 07.12.2026)

| Izvor | Sudovi | Dostupnost | Odluka |
|---|---|---|---|
| vrh.sud.rs | Vrhovni sud, VKS, VSS | javno, bez CAPTCHA-e | uvučeno (od 2018) |
| ustavni.sud.rs | Ustavni sud, 21.389 odluka | javno, bez CAPTCHA-e | uvučeno |
| sudskapraksa.sud.rs | apelacioni (4), viši, Upravni, Privredni apelacioni, Prekršajni apelacioni | reCAPTCHA samo na listi; detalji i fajlovi javni | lista uz ručno rešenu CAPTCHA-u (`portal-links`), tekstovi `portal-fetch`; zvaničan pristup i dalje poželjan |
| PIS – sudska praksa | svi nivoi | HTTP 401, plaćena pretplata | ne |
| sajtovi pojedinih sudova | apelacioni BG, NS, KG | uglavnom linkuju na portal + po neki PDF bilten | ne vredi |
| osnovni sudovi | — | ne objavljuju odluke sistematski | nema izvora |

## Nacrt

> **Vrhovnom sudu — Odeljenje sudske prakse / administratoru portala sudskapraksa.sud.rs**
>
> **Predmet:** Zahtev za pristup podacima portala sudske prakse u mašinski čitljivom obliku
>
> Razvijamo besplatan alat za pretragu sudske prakse namenjen advokatima, koji već koristi
> javno objavljene odluke Vrhovnog suda sa vrh.sud.rs i odluke Ustavnog suda.
> Molimo vas da nam omogućite pristup anonimizovanim odlukama objavljenim na portalu
> sudskapraksa.sud.rs (apelacioni, viši, Upravni i Privredni apelacioni sud) u mašinski
> čitljivom obliku: izvoz (CSV/JSON/XML), API ili dozvolu za automatsko preuzimanje uz
> ograničenu brzinu zahteva.
>
> Preuzimanje bi bilo pristojnim tempom (1 zahtev na nekoliko sekundi), uz navođenje izvora
> i linka na portal uz svaku odluku. Odluke ne bismo menjali.
>
> Ukoliko se zahtev tretira kao zahtev za pristup informacijama od javnog značaja, molimo
> da se postupi po Zakonu o slobodnom pristupu informacijama od javnog značaja.
>
> [Ime, kontakt, datum]

## Nepotvrđeno

Kome se tačno šalje — Vrhovnom sudu ili Ministarstvu pravde — nije potvrđeno.
Na portalu nije nađen kontakt za podatke, pa adresu treba proveriti pre slanja.
