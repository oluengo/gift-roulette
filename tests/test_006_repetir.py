"""GRO-006: con sesión de Nostr, repetir el sorteo seis veces; en la página del evento el participante debe ver la asignación del último."""
import asyncio
from lib import *

PEOPLE = [("Ana", "611000001", NP_ANA), ("Bob", "611000002", ""), ("Carl", "611000003", ""), ("Dan", "611000004", "")]

async def main():
    ok = True
    async with browser(8792) as ctx:
        pg = await ctx.new_page(); await pg.add_init_script(shim(SK_ORG)); await pg.goto(ctx.url)
        await pg.click("#myExt"); await pg.wait_for_selector("#myList:not(.hidden) #myNew", timeout=20000)
        await fill_people(pg, PEOPLE)
        await pg.fill("#title", "Prueba"); await pg.fill("#date", FUTURE)
        seen = []
        for i in range(6):
            await click_draw(pg)
            ana = [l for l in await links(pg) if l[0] == "Ana"][0]
            seen.append(await reveal(ctx, ana[2], ana[1]))
        panel = await pg.get_attribute("#panelLink", "href")
        print("asignaciones de Ana en los 6 sorteos (por su enlace):", seen)
        p = await ctx.new_page(); await p.add_init_script(shim(SK_ANA)); await p.goto(panel)
        await p.wait_for_selector("#evMine:not(.hidden)", timeout=20000)
        await p.click("#evExt"); await p.wait_for_selector("#evResult .big", timeout=30000)
        shown = await p.inner_text("#evResult .big")
        wraps = sum(1 for e in ctx.relay.store.values() if e["kind"] == 1059)
        ok &= report("la página del evento enseña la asignación del último sorteo", shown == seen[-1],
                     f"enseña «{shown}», último «{seen[-1]}», primero «{seen[0]}»; mensajes para Ana en el relay: {wraps}")
    print("RESULT", "OK" if ok else "FALLA")

asyncio.run(main())
