import asyncio
import math
import time

aktivni = 0
najvise_aktivnih = 0


async def obradi_zahtjev(broj_zahtjeva, semafor):
    global aktivni, najvise_aktivnih
    async with semafor:
        aktivni += 1
        najvise_aktivnih = max(najvise_aktivnih, aktivni)
        print(f"Zahtjev {broj_zahtjeva}: započinje obradu (aktivnih: {aktivni})")
        await asyncio.sleep(1)
        aktivni -= 1
        print(f"Zahtjev {broj_zahtjeva}: obrada završena")


async def pokreni(ogranicenje, broj_zahtjeva=8, trajanje_obrade=1):
    global aktivni, najvise_aktivnih
    aktivni = 0
    najvise_aktivnih = 0

    print(f"\nOgraničenje konkurentnosti: {ogranicenje}")
    start = time.perf_counter()
    semafor = asyncio.Semaphore(ogranicenje)
    await asyncio.gather(*[obradi_zahtjev(broj, semafor) for broj in range(1, broj_zahtjeva + 1)])
    elapsed = time.perf_counter() - start

    procjena = math.ceil(broj_zahtjeva / ogranicenje) * trajanje_obrade
    print(f"Najveći broj aktivnih zahtjeva: {najvise_aktivnih}")
    print(f"Ukupno vrijeme: {elapsed:.2f} s")
    print(f"Procjena: ceil({broj_zahtjeva} / {ogranicenje}) * {trajanje_obrade} s = {procjena} s")


async def main():
    await pokreni(3)
    await pokreni(4)


asyncio.run(main())