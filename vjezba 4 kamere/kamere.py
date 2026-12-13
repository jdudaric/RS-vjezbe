import asyncio
import os
import time

import aiohttp

BASE_URL = "https://fipubot.unipu.hr/rs3"


async def prijava(session):
    async with session.post(f"{BASE_URL}/auth/login",json={"unipu_email": os.environ["UNIPU_EMAIL"],"lozinka": os.environ["LOZINKA"]}) as odgovor:
        podaci = await odgovor.json()
        return podaci["access_token"]


async def popis_kamera(session, token):
    async with session.get(f"{BASE_URL}/kamere",headers={"Authorization": f"Bearer {token}"}) as odgovor:
        kamere = await odgovor.json()
        for kamera in kamere:
            print(f"{kamera['kamera_id']}  {kamera['grad']}  {kamera['ulaz']}")
        return kamere


async def dohvati_ocitanje(session, token, kamera_id):
    async with session.get(f"{BASE_URL}/kamere/{kamera_id}/ocitanje",params={"interval": "jutro"},headers={"Authorization": f"Bearer {token}"}) as odgovor:
        if odgovor.status == 200:
            return odgovor.status, await odgovor.json()
        return odgovor.status, None


async def sekvencijalno(session, token, ids):
    rezultati = []
    for kid in ids:
        rezultati.append(await dohvati_ocitanje(session, token, kid))
    return rezultati


async def konkurentno(session, token, ids, najvise):
    sem = asyncio.Semaphore(najvise)

    async def ogranici(kid):
        async with sem:
            return await dohvati_ocitanje(session, token, kid)

    return await asyncio.gather(*(ogranici(kid) for kid in ids))


async def izmjeri(naziv, korutina):
    start = time.perf_counter()
    rezultati = await korutina
    trajanje = time.perf_counter() - start
    uspjesnih = 0
    for status, podaci in rezultati:
        if status == 200:
            uspjesnih += 1
    print(f"{naziv:<28}{trajanje:>8.2f} s{uspjesnih:>6} uspjesnih")


async def zadatak1(session, token, ids):
    await izmjeri("Sekvencijalno", sekvencijalno(session, token, ids))
    await izmjeri("Konkurentno, najvise 2", konkurentno(session, token, ids, 2))
    await izmjeri("Konkurentno, najvise 6", konkurentno(session, token, ids, 6))


async def posalji_ocitanje(session, token, kamera_id, scenarij, pokusaj):
    async with session.get(f"{BASE_URL}/kamere/{kamera_id}/ocitanje",params={"interval": "jutro", "scenarij": scenarij, "pokusaj": pokusaj},headers={"Authorization": f"Bearer {token}"}) as odgovor:
        return odgovor.status


async def zadatak2_korak1(session, token):
    status = await posalji_ocitanje(session, token, "PU-02", "normalno", 1)
    print(f"PU-02 normalno: {status}")

    status = await posalji_ocitanje(session, token, "PU-02", "poteskoce", 1)
    print(f"PU-02 poteskoce, pokusaj=1: {status}")

    status = await posalji_ocitanje(session, token, "PU-02", "poteskoce", 2)
    print(f"PU-02 poteskoce, pokusaj=2: {status}")


async def dohvati_s_retry(session, token, kamera_id, scenarij, timeout=None, backoff=False, cekaj_429=False, ispis=True):
    max_pokusaja = 3
    if timeout is None:
        ct = None
    else:
        ct = aiohttp.ClientTimeout(total=timeout)

    rezultat = {"status": None, "podaci": None, "prvi_status": None, "retry_after": None}

    for pokusaj in range(1, max_pokusaja + 1):
        pauza = 0
        try:
            async with session.get(f"{BASE_URL}/kamere/{kamera_id}/ocitanje",params={"interval": "jutro", "scenarij": scenarij, "pokusaj": pokusaj},headers={"Authorization": f"Bearer {token}"},timeout=ct) as odgovor:
                status = odgovor.status
                rezultat["status"] = status
                if rezultat["prvi_status"] is None:
                    rezultat["prvi_status"] = status
                if ispis:
                    print(f"  {kamera_id} pokusaj {pokusaj}: status {status}")

                if status == 200:
                    rezultat["podaci"] = await odgovor.json()
                    return rezultat

                if status == 503:
                    if backoff:
                        pauza = 0.5 * 2 ** (pokusaj - 1)
                elif status == 429:
                    rezultat["retry_after"] = odgovor.headers.get("Retry-After")
                    if not cekaj_429:
                        return rezultat
                    pauza = int(rezultat["retry_after"])
                else:
                    return rezultat
        except asyncio.TimeoutError:
            rezultat["status"] = "timeout"
            if rezultat["prvi_status"] is None:
                rezultat["prvi_status"] = "timeout"
            if ispis:
                print(f"  {kamera_id} pokusaj {pokusaj}: timeout")
            if backoff:
                pauza = 0.5 * 2 ** (pokusaj - 1)

        if pokusaj < max_pokusaja and pauza > 0:
            if ispis:
                print(f"  cekam {pauza} s prije pokusaja {pokusaj + 1}")
            await asyncio.sleep(pauza)

    return rezultat


async def zadatak2_korak2(session, token):
    print("Korak 2: PU-02 poteskoce s retryjem")
    rezultat = await dohvati_s_retry(session, token, "PU-02", "poteskoce")
    print(f"  Konacni status: {rezultat['status']}")
    print(f"  Podaci: {rezultat['podaci']}")


async def zadatak2_korak3(session, token):
    print("Korak 3: RO-02 poteskoce, timeout 1 s, backoff")
    rezultat = await dohvati_s_retry(session, token, "RO-02", "poteskoce", timeout=1, backoff=True)
    print(f"  Konacni status: {rezultat['status']}")


async def masovni_pokus(token, cekaj_429):
    n = 160
    veza = aiohttp.TCPConnector(limit=n)
    async with aiohttp.ClientSession(connector=veza) as session:
        zadaci = []
        for i in range(n):
            zadaci.append(dohvati_s_retry(session, token, "PU-01", "normalno", cekaj_429=cekaj_429, ispis=False))

        start = time.perf_counter()
        rezultati = await asyncio.gather(*zadaci)
        trajanje = time.perf_counter() - start

    prvi_200 = 0
    prvi_429 = 0
    ostalo = 0
    retry_after_vrijednosti = []
    naknadno_uspjelo = 0

    for r in rezultati:
        if r["prvi_status"] == 200:
            prvi_200 += 1
        elif r["prvi_status"] == 429:
            prvi_429 += 1
            if r["retry_after"] not in retry_after_vrijednosti:
                retry_after_vrijednosti.append(r["retry_after"])
            if r["status"] == 200:
                naknadno_uspjelo += 1
        else:
            ostalo += 1

    print(f"  Zahtjeva: {n}, trajanje: {trajanje:.2f} s")
    print(f"  Prvi pokusaj 200: {prvi_200}, 429: {prvi_429}, ostalo: {ostalo}")
    if prvi_429 == 0:
        print("  Nijedan zahtjev nije dobio 429, svi su uspjeli.")
    else:
        print(f"  Retry-After: {retry_after_vrijednosti}")
    if cekaj_429:
        print(f"  Od {prvi_429} odbijenih naknadno uspjelo: {naknadno_uspjelo}")


async def zadatak2_korak4(token):
    print("Korak 4: 160 zahtjeva odjednom, bez cekanja na 429")
    await masovni_pokus(token, cekaj_429=False)


async def zadatak2_korak5(token):
    print("Korak 5: 160 zahtjeva odjednom, s cekanjem Retry-After")
    await masovni_pokus(token, cekaj_429=True)


async def main():
    async with aiohttp.ClientSession() as session:
        token = await prijava(session)
        kamere = await popis_kamera(session, token)
        ids = []
        for k in kamere:
            ids.append(k["kamera_id"])

        # await zadatak1(session, token, ids)

        await zadatak2_korak1(session, token)
        await zadatak2_korak2(session, token)
        await zadatak2_korak3(session, token)

    await zadatak2_korak4(token)
    await zadatak2_korak5(token)


asyncio.run(main())
