# RS vježba: Konkurentna obrada zahtjeva prema poslužitelju "Kamere"

Python klijent (`aiohttp`) za poslužitelj `https://fipubot.unipu.hr/rs3`.

## Pokretanje

```bash
python3 -m pip install aiohttp
export UNIPU_EMAIL="imeprezime@unipu.hr"
export LOZINKA="lozinka_iz_registracije"
python3 kamere.py
```

Lozinka se čita iz varijable okruženja i nije u repozitoriju.

## Zadatak 0: pristup poslužitelju

### Rute iz Swagger dokumentacije

| Metoda | Putanja | Opis |
|---|---|---|
| GET | /health | provjera dostupnosti |
| POST | /auth/register | registracija (`unipu_email`), vraća lozinku |
| POST | /auth/login | prijava (`unipu_email`, `lozinka`), vraća `access_token` |
| GET | /kamere | popis kamera (potreban token) |
| GET | /kamere/{kamera_id}/ocitanje | očitanje kamere (potreban token) |

### curl naredbe

Zahtjev za token:

```bash
curl -s -X POST https://fipubot.unipu.hr/rs3/auth/login \
  -H "Content-Type: application/json" \
  -d "{\"unipu_email\": \"$UNIPU_EMAIL\", \"lozinka\": \"$LOZINKA\"}"
```

Popis kamera pomoću tokena:

```bash
curl -s https://fipubot.unipu.hr/rs3/kamere \
  -H "Authorization: Bearer $TOKEN"
```

### Ispis klijenta (popis kamera)

```text
PU-01  Pula  sjever
PU-02  Pula  jug
RO-01  Rovinj  sjever
RO-02  Rovinj  jug
PO-01  Poreč  sjever
PO-02  Poreč  jug
```

## Zadatak 1: sekvencijalni i konkurentni dohvat (interval: jutro)

| Način dohvata | Izmjereno trajanje (s) | Broj uspješnih očitanja |
|---|---|---|
| Sekvencijalno | 1,97 | 6 |
| Konkurentno, najviše 2 aktivna zahtjeva | 0,95 | 6 |
| Konkurentno, najviše 6 aktivnih zahtjeva | 0,34 | 6 |

Razlika u trajanju: svaka kamera odgovara oko 0,3 s, pa se kod sekvencijalnog dohvata ta čekanja zbrajaju (6 puta 0,3 s), a kod konkurentnog se preklapaju, tako da trajanje ovisi o tome koliko zahtjeva smije biti aktivno istodobno. Zbroj vozila se razlikuje među mjerenjima jer se vrijednosti generiraju nasumično, ali to ne utječe na trajanje.

## Zadatak 2: testiranje konkurentnosti

### 2.1 Statusi na kameri PU-02

| Zahtjev | HTTP status |
|---|---|
| scenarij=normalno | 200 |
| scenarij=poteskoce, pokusaj=1 | 503 |
| scenarij=poteskoce, pokusaj=2 | 200 |

### 2.2 Retry (najviše 3 pokušaja)

Korutina `dohvati_s_retry` ponavlja zahtjev kad dobije 503 ili istekne vrijeme čekanja, a parametar `pokusaj` se povećava. Pri prvom uspjehu odmah vraća rezultat. Ispis za PU-02 u scenariju poteskoce:

```text
  PU-02 pokusaj 1: status 503
  PU-02 pokusaj 2: status 200
```

### 2.3 Eksponencijalni backoff (RO-02, scenarij poteskoce, timeout 1 s)

Prije drugog pokušaja čeka se 0,5 s, a prije trećeg 1 s. Svaki zahtjev na RO-02 traje oko 3 s, pa pri timeoutu od 1 s sva tri pokušaja ističu. Ispis:

```text
  RO-02 pokusaj 1: timeout
  cekam 0.5 s prije pokusaja 2
  RO-02 pokusaj 2: timeout
  cekam 1.0 s prije pokusaja 3
  RO-02 pokusaj 3: timeout
```

### 2.4 160 istodobnih zahtjeva (bez semafora, TCPConnector(limit=160))

| Prvi pokušaj 200 | Prvi pokušaj 429 | Retry-After |
|---|---|---|
| 119 | 41 | 30 s |

Od 160 istodobnih zahtjeva 119 je pri prvom pokušaju dobilo 200, a 41 je odbijeno s 429. Poslužitelj u zaglavlju `Retry-After` vraća 30 (sekundi). Ukupno trajanje pokusa bilo je 0,63 s.

### 2.5 Automatsko čekanje nakon 429

Klijent čita `Retry-After`, čeka toliko sekundi i ponavlja samo taj zahtjev ako je preostao pokušaj. Pri ponovljenom pokusu opet je 41 zahtjev dobio 429, a svih 41 je nakon čekanja od 30 s uspjelo. Ukupno trajanje pokusa bilo je 30,77 s.

| Odbijenih (429) | Naknadno uspjelo |
|---|---|
| 41 | 41 |

## Primjer završnog izvještaja

```text
Korak 2: PU-02 poteskoce s retryjem
  PU-02 pokusaj 1: status 503
  PU-02 pokusaj 2: status 200
  Konacni status: 200
Korak 3: RO-02 poteskoce, timeout 1 s, backoff
  RO-02 pokusaj 1: timeout
  cekam 0.5 s prije pokusaja 2
  RO-02 pokusaj 2: timeout
  cekam 1.0 s prije pokusaja 3
  RO-02 pokusaj 3: timeout
  Konacni status: timeout
Korak 4: 160 zahtjeva odjednom, bez cekanja na 429
  Zahtjeva: 160, trajanje: 0.63 s
  Prvi pokusaj 200: 119, 429: 41, ostalo: 0
  Retry-After: ['30']
Korak 5: 160 zahtjeva odjednom, s cekanjem Retry-After
  Zahtjeva: 160, trajanje: 30.77 s
  Prvi pokusaj 200: 119, 429: 41, ostalo: 0
  Retry-After: ['30']
  Od 41 odbijenih naknadno uspjelo: 41
```
