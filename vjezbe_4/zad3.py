import asyncio

PONASANJE = {
    1: (0.2, 48),
    2: (2, 65),
    3: (0.1, None),
    4: (0.4, 52),
}


async def dohvati_brzinu(kamera_id):
    trajanje, brzina = PONASANJE[kamera_id]
    await asyncio.sleep(trajanje)
    if kamera_id == 3:
        raise ConnectionError("kamera nije dostupna")
    return brzina


async def obradi_ocitanje(kamera_id):
    try:
        brzina = await asyncio.wait_for(dohvati_brzinu(kamera_id), timeout=1)
        return kamera_id, brzina, None
    except asyncio.TimeoutError:
        return kamera_id, None, "istek vremena"
    except ConnectionError as e:
        return kamera_id, None, f"pogreška veze ({e})"


async def main():
    rezultati = await asyncio.gather(*[obradi_ocitanje(kamera_id) for kamera_id in PONASANJE])

    brzine = []
    for kamera_id, brzina, razlog in rezultati:
        if brzina is not None:
            print(f"Kamera {kamera_id}: {brzina} km/h")
            brzine.append(brzina)
        else:
            print(f"Kamera {kamera_id}: neuspjeh - {razlog}")

    if brzine:
        print(f"\nProsječna brzina: {sum(brzine) / len(brzine):.0f} km/h")
    else:
        print("\nNijedna kamera nije odgovorila, prosječnu brzinu nije moguće izračunati.")


asyncio.run(main())
