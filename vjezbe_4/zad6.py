import asyncio

import aiohttp

SIMULACIJA = False
POKUSAJI_SIMULACIJE = {}


async def dohvati_cinjenicu(klijent, broj_zahtjeva):
    if SIMULACIJA:
        POKUSAJI_SIMULACIJE[broj_zahtjeva] = POKUSAJI_SIMULACIJE.get(broj_zahtjeva, 0) + 1
        pokusaj = POKUSAJI_SIMULACIJE[broj_zahtjeva]
        if broj_zahtjeva == 2 and pokusaj == 1:
            await asyncio.sleep(3)
        if broj_zahtjeva == 5:
            raise aiohttp.ClientResponseError(None, (), status=503, message="Service Unavailable")
        await asyncio.sleep(0.1)
        return f"Simulirana činjenica {broj_zahtjeva}"

    async with klijent.get("https://catfact.ninja/fact") as response:
        response.raise_for_status()
        podaci = await response.json()
        return podaci["fact"]


async def dohvati_s_ponavljanjem(klijent, broj_zahtjeva, semafor):
    max_pokusaja = 3
    odgoda = 0.5

    for pokusaj in range(1, max_pokusaja + 1):
        try:
            async with semafor:
                cinjenica = await asyncio.wait_for(dohvati_cinjenicu(klijent, broj_zahtjeva), timeout=2)
            return broj_zahtjeva, pokusaj, cinjenica, None
        except asyncio.TimeoutError:
            razlog = "istek vremena"
        except aiohttp.ClientResponseError as e:
            if e.status != 503:
                return broj_zahtjeva, pokusaj, None, f"HTTP status {e.status}"
            razlog = "503 Service Unavailable"
        except aiohttp.ClientError as e:
            return broj_zahtjeva, pokusaj, None, f"pogreška veze ({type(e).__name__})"

        if pokusaj == max_pokusaja:
            return broj_zahtjeva, pokusaj, None, razlog

        await asyncio.sleep(odgoda)
        odgoda *= 2


async def izvrsi(simulacija):
    global SIMULACIJA
    SIMULACIJA = simulacija
    POKUSAJI_SIMULACIJE.clear()

    naziv = "simulacija" if simulacija else "stvarni API"
    print(f"\n=== Dohvat ({naziv}) ===")

    semafor = asyncio.Semaphore(3)
    async with aiohttp.ClientSession() as klijent:
        tasks = [
            asyncio.create_task(dohvati_s_ponavljanjem(klijent, broj, semafor))
            for broj in range(1, 9)
        ]
        rezultati = await asyncio.gather(*tasks)

    dohvaceno = 0
    neuspjesno = 0
    ukupno_pokusaja = 0
    for broj_zahtjeva, pokusaji, cinjenica, razlog in rezultati:
        ukupno_pokusaja += pokusaji
        if cinjenica is not None:
            dohvaceno += 1
            print(f"Zahtjev {broj_zahtjeva} (pokušaja: {pokusaji}): {cinjenica}")
        else:
            neuspjesno += 1
            print(f"Zahtjev {broj_zahtjeva} (pokušaja: {pokusaji}): neuspjeh - {razlog}")

    print(f"\nDohvaćeno činjenica: {dohvaceno}")
    print(f"Neuspješnih zahtjeva: {neuspjesno}")
    print(f"Ukupno pokušaja: {ukupno_pokusaja}")


async def main():
    await izvrsi(True)
    await izvrsi(False)


asyncio.run(main())