import asyncio

import aiohttp


async def dohvati_cinjenicu(klijent, broj_zahtjeva):
    async with klijent.get("https://catfact.ninja/fact") as response:
        response.raise_for_status()
        podaci = await response.json()
        print(f"Zahtjev {broj_zahtjeva}: odgovor primljen")
        return broj_zahtjeva, podaci["fact"], podaci["length"]


async def main():
    async with aiohttp.ClientSession() as klijent:
        tasks = [
            asyncio.create_task(dohvati_cinjenicu(klijent, broj))
            for broj in range(1, 6)
        ]
        rezultati = await asyncio.gather(*tasks)

    broj_zahtjeva, tekst, duljina = max(rezultati, key=lambda r: r[2])
    print("\nNajdulja činjenica:")
    print(tekst)
    print(f"Duljina: {duljina}")
    print(f"Dohvaćena zahtjevom broj: {broj_zahtjeva}")


asyncio.run(main())
