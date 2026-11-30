import asyncio
import time


async def posalji_zahtjev(kamera_id, trajanje):
    print(f"Kamera {kamera_id}: šaljemo zahtjev")
    await asyncio.sleep(trajanje)
    print(f"Kamera {kamera_id}: odgovor primljen")
    return kamera_id


async def main():
    zahtjevi = [(1, 3), (2, 1), (3, 2)]

    print("Predviđeno trajanje sekvencijalno: 3 + 1 + 2 = 6 s")
    print("Predviđeno trajanje konkurentno: max(3, 1, 2) = 3 s")

    print("\nSekvencijalno slanje:")
    start = time.perf_counter()
    rezultati_sekvencijalno = []
    for kamera_id, trajanje in zahtjevi:
        rezultat = await posalji_zahtjev(kamera_id, trajanje)
        rezultati_sekvencijalno.append(rezultat)
    end = time.perf_counter()
    print(f"Rezultati: {rezultati_sekvencijalno}")
    print(f"Sekvencijalno izvršavanje trajanje {end - start:.2f} s.")

    print("\nKonkurentno slanje:")
    start = time.perf_counter()
    rezultati_konkurentno = await asyncio.gather(*[posalji_zahtjev(kamera_id, trajanje) for kamera_id, trajanje in zahtjevi])
    end = time.perf_counter()
    print(f"Rezultati: {rezultati_konkurentno}")
    print(f"Konkurentno izvršavanje traje {end - start:.2f} s.")

    print("\nOdgovori su stizali redoslijedom 2, 3, 1 jer kamera 2 odgovara nakon 1 s,")
    print("kamera 3 nakon 2 s, a kamera 1 nakon 3 s. Lista koju vraća gather()")
    print("uvijek je poredana redoslijedom predanih korutina (1, 2, 3).")


asyncio.run(main())
