import asyncio

TRAJANJA = {1: 0.8, 2: 0.6, 3: 0.1}


async def dohvati_brzinu(pokusaj):
    await asyncio.sleep(TRAJANJA[pokusaj])
    return 54


async def dohvati_s_ponavljanjem():
    max_pokusaja = 3
    odgoda = 0.5
    poslano_zahtjeva = 0
    cekanja = 0

    for pokusaj in range(1, max_pokusaja + 1):
        print(f"Pokušaj {pokusaj}/{max_pokusaja}")
        poslano_zahtjeva += 1
        try:
            brzina = await asyncio.wait_for(dohvati_brzinu(pokusaj), timeout=0.3)
        except asyncio.TimeoutError:
            if pokusaj == max_pokusaja:
                print("Istek vremena. Odustajemo.")
                break
            print(f"Istek vremena. Sljedeći pokušaj za {odgoda} s.")
            await asyncio.sleep(odgoda)
            cekanja += 1
            odgoda *= 2
        else:
            print(f"Uspjeh: {brzina} km/h")
            print(f"Poslano zahtjeva: {poslano_zahtjeva}, čekanja između pokušaja: {cekanja}")
            return brzina

    print(f"Neuspjeh. Poslano zahtjeva: {poslano_zahtjeva}, čekanja između pokušaja: {cekanja}")
    return None


async def main():
    print("Slučaj 1: treći pokušaj traje 0,1 s")
    await dohvati_s_ponavljanjem()

    TRAJANJA[3] = 0.8
    print("\nSlučaj 2: treći pokušaj traje 0,8 s")
    await dohvati_s_ponavljanjem()


asyncio.run(main())
