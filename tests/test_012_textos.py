"""GRO-012: header and participant footer say what is sent (the "seen" notice) instead of "nothing is stored"."""
import asyncio, re
from lib import *

WANT = {
    "es": ("Sin servidor propio: el reparto va cifrado.", "El reparto va cifrado en tu enlace. Al abrirlo, quien organiza recibe un aviso de «visto», sin nombres."),
    "ca": ("Sense servidor propi: el repartiment va xifrat.", "El repartiment va xifrat al teu enllaç. En obrir-lo, qui organitza rep un avís de «vist», sense noms."),
    "en": ("No server of our own: the draw is encrypted.", "The draw is encrypted in your link. When you open it, the organizer gets a “seen” notice, with no names."),
}
OLD = r"No se guarda nada en ningún servidor|No es desa res a cap servidor|Nothing is stored on any server"

async def main():
    ok = True
    async with browser(8799) as ctx:
        pg = await ctx.new_page(); await pg.goto(ctx.url)
        await fill_people(pg, [("Ana", "611000001", ""), ("Bob", "611000002", ""), ("Carl", "611000003", ""), ("Dan", "611000004", "")])
        await pg.fill("#date", FUTURE); await click_draw(pg)
        _, pin, url = (await links(pg))[0]
        part = await ctx.new_page(); await part.goto(url)
        for lang, (sub, foot) in WANT.items():
            await pg.click(f'.seg button[data-lang="{lang}"]'); await part.click(f'.seg button[data-lang="{lang}"]')
            h = await pg.inner_text(".hero p"); f = await part.inner_text(".foot")
            ok &= report(f"{lang}: header ends with the new sentence", h.strip().endswith(sub), h)
            ok &= report(f"{lang}: participant footer", f.strip() == foot, f)
        # same text whether or not the link carries a "seen" key (it is encrypted until the PIN)
        await part.click('.seg button[data-lang="es"]'); before = await part.inner_text(".foot")
        await part.fill("#pin", pin); await part.click("#unlock"); await part.wait_for_selector("#pShow:not(.hidden)")
        ok &= report("footer text does not change after the PIN", await part.inner_text(".foot") == before)
    html = open(ROOT + "/index.html", encoding="utf-8").read(); readme = open(ROOT + "/README.md", encoding="utf-8").read()
    ok &= report("no «nothing is stored» left in the page", not re.search(OLD, html))
    ok &= report("README mentions the empty Seen notice", 'The only thing published is the empty "Seen" notice' in readme)
    print("RESULT", "OK" if ok else "FALLA")

asyncio.run(main())
