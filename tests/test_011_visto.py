"""GRO-011: indicar si cada persona ya ha visto su resultado (enlace + PIN o página del evento)."""
import asyncio, json
from lib import *

PEOPLE = [("Ana", "611000001", ""), ("Bob", "611000002", NP_ANA), ("Carl", "611000003", ""), ("Dan", "611000004", "")]

async def seen_badges(pg):
    return await pg.evaluate("Object.fromEntries([...document.querySelectorAll('#resBody tr')].map(tr => [tr.querySelector('b').textContent, (tr.querySelector('.seen')||{}).className + '|' + ((tr.querySelector('.seen')||{}).textContent||'')]))")

async def main():
    ok = True
    async with browser(8796) as ctx:
        pg = await ctx.new_page(); await pg.add_init_script(shim(SK_ORG)); await pg.goto(ctx.url)
        await pg.click("#myExt"); await pg.wait_for_selector("#myList:not(.hidden) #myNew", timeout=20000)
        await fill_people(pg, PEOPLE); await pg.fill("#title", "Visto"); await pg.fill("#date", FUTURE)
        await click_draw(pg)
        b0 = await seen_badges(pg)
        ok &= report("tras sortear, nadie visto", all(v.startswith("seen|") for v in b0.values()), str(b0))
        ok &= report("aparece la pista de «Visto»", await pg.is_visible("#seenHint"))
        L = {n: (pin, url) for n, pin, url in await links(pg)}
        # Ana abre su enlace con el PIN incorrecto: no cuenta
        p = await ctx.new_page(); await p.goto(L["Ana"][1]); await p.fill("#pin", "0000" if L["Ana"][0] != "0000" else "1111"); await p.click("#unlock"); await p.wait_for_timeout(2500); await p.close()
        await pg.wait_for_timeout(800)
        ok &= report("PIN incorrecto no marca visto", (await seen_badges(pg))["Ana"].startswith("seen|"))
        # Ana con el PIN correcto: se marca en directo
        await reveal(ctx, L["Ana"][1], L["Ana"][0])
        await pg.wait_for_function("[...document.querySelectorAll('#resBody tr')].some(tr => tr.querySelector('b').textContent==='Ana' && tr.querySelector('.seen.on'))", timeout=15000)
        b1 = await seen_badges(pg)
        ok &= report("Ana: «Visto» en directo, el resto sin ver", "on" in b1["Ana"] and all(v.startswith("seen|") for k, v in b1.items() if k != "Ana"), str(b1))
        # Bob (npub) lo ve en la página del evento
        panel = await pg.get_attribute("#panelLink", "href")
        e = await ctx.new_page(); await e.add_init_script(shim(SK_ANA)); await e.goto(panel)
        await e.wait_for_selector("#evMine:not(.hidden)", timeout=20000); await e.click("#evExt"); await e.wait_for_selector("#evResult .big", timeout=30000)
        await pg.wait_for_function("[...document.querySelectorAll('#resBody tr')].some(tr => tr.querySelector('b').textContent==='Bob' && tr.querySelector('.seen.on'))", timeout=15000)
        ok &= report("Bob: visto desde la página del evento (Nostr)", "on" in (await seen_badges(pg))["Bob"])
        # otro dispositivo: «Mis sorteos» cuenta los vistos y la tabla los enseña al abrir
        p2 = await ctx.new_page(); await p2.add_init_script(shim(SK_ORG)); await p2.goto(ctx.url)
        await p2.click("#myExt"); await p2.wait_for_selector("#myList .item", timeout=20000)
        meta = await p2.inner_text("#myList .item .tx span")
        ok &= report("«Mis sorteos» enseña 👀 2/4", "👀 2/4" in meta, meta)
        await p2.click("#myList .item .op"); await p2.wait_for_selector("#results:not(.hidden)"); await p2.wait_for_timeout(1500)
        b2 = await seen_badges(p2)
        ok &= report("al abrir el sorteo, Ana y Bob vistos", "on" in b2["Ana"] and "on" in b2["Bob"] and b2["Carl"].startswith("seen|"), str(b2))
        # privacidad: los avisos públicos no llevan nombres ni enlazan con el sorteo
        seenev = [x for x in ctx.relay.store.values() if x["kind"] == 30078 and ["d", "seen"] in x["tags"]]
        leak = any(n in json.dumps(x) for x in seenev for n in ["Ana", "Bob", "Carl", "Dan", "Visto"])
        ok &= report("avisos «visto» sin nombres ni datos del sorteo", len(seenev) >= 2 and not leak and all(x["content"] == "" for x in seenev), f"{len(seenev)} avisos")
    print("RESULT", "OK" if ok else "FALLA")

asyncio.run(main())
