"""GRO-007: 00 en teléfonos, fecha pasada, «No cierres» solo sin sesión, «ni siquiera tú», etiquetas accesibles, botones dentro de enlaces."""
import asyncio, re
from lib import *

PEOPLE = [("Ana", "0034611000001", ""), ("Bob", "+34 611 000 002", ""), ("Carl", "611000003", ""), ("Dan", "611000004", "")]

async def main():
    ok = True
    async with browser(8793) as ctx:
        pg = await ctx.new_page(); await pg.goto(ctx.url)
        # 1) 00 inicial
        nums = await pg.evaluate("['0034611000001','+34 611 000 002','611000003','0044 7700 900123'].map(waNumber)")
        ok &= report("waNumber quita el 00 inicial", nums == ["34611000001", "34611000002", "34611000003", "447700900123"], str(nums))
        # 2) fecha pasada
        await fill_people(pg, PEOPLE); await pg.fill("#title", "Prueba"); await pg.fill("#date", "2020-01-01")
        await pg.click("#draw"); await pg.wait_for_timeout(600); msg = await pg.inner_text("#drawMsg")
        blocked = await pg.evaluate("document.querySelector('#results').classList.contains('hidden')")
        near = await pg.evaluate("(() => { const d = document.querySelector('#date'); const box = d.closest('div'); return box.innerText; })()")
        ok &= report("fecha pasada: no se sortea", blocked, msg)
        ok &= report("fecha pasada: mensaje junto al campo", any(w in near.lower() for w in ["pasad", "past"]), near.replace("\n", " | "))
        # 3) «No cierres» sin sesión sí, con sesión no
        await pg.fill("#date", FUTURE); await click_draw(pg)
        nosess = await pg.inner_text("#results")
        ok &= report("sin sesión se avisa de no cerrar la página", "No cierres" in nosess)
        p2 = await ctx.new_page(); await p2.add_init_script(shim(SK_ORG)); await p2.goto(ctx.url)
        await p2.click("#myExt"); await p2.wait_for_selector("#myList:not(.hidden) #myNew", timeout=20000)
        await fill_people(p2, [(n, "61100000" + str(i), "") for i, (n, _, _) in enumerate(PEOPLE)])
        await p2.fill("#title", "Con sesión"); await p2.fill("#date", FUTURE); await click_draw(p2)
        sess = await p2.evaluate("document.querySelector('#results').innerText")
        ok &= report("con sesión no se dice «No cierres esta página»", "No cierres" not in sess)
        # 4) «ni siquiera tú» en ningún idioma
        html = open(ROOT + "/index.html", encoding="utf-8").read()
        ok &= report("sin «ni siquiera tú» / «ni tan sols tu» / «not even you»", not re.search(r"ni siquiera tú|ni tan sols tu|not even you", html))
        # 6) etiquetas accesibles traducidas y sin <button> dentro de <a>
        for lang in ["ca", "en"]:
            await pg.click(f'.seg button[data-lang="{lang}"]')
            seg = await pg.get_attribute(".seg", "aria-label"); cur = await pg.get_attribute("#currency", "aria-label")
            want = {"ca": ("Idioma", "Moneda"), "en": ("Language", "Currency")}[lang]
            ok &= report(f"etiquetas accesibles en {lang}", (seg, cur) == want, f"idioma={seg!r} moneda={cur!r}")
        await pg.click('.seg button[data-lang="es"]')
        seg = await pg.get_attribute(".seg", "aria-label"); cur = await pg.get_attribute("#currency", "aria-label")
        ok &= report("etiquetas accesibles en es", seg == "Idioma" and cur == "Moneda", f"idioma={seg!r} moneda={cur!r}")
        nested = await pg.evaluate("document.querySelectorAll('a button').length") + await p2.evaluate("document.querySelectorAll('a button').length")
        nested_html = len(re.findall(r"<a [^>]*>\s*<button", html))
        ok &= report("ningún botón dentro de un enlace", nested == 0 and nested_html == 0, f"en la página: {nested}; en el HTML: {nested_html}")
        # 5) README
        readme = open(ROOT + "/README.md", encoding="utf-8").read()
        ok &= report("README: la moneda de serie es sats", "currency follows your region" not in readme and "sats" in readme.split("## Browser storage")[-1])
    print("RESULT", "OK" if ok else "FALLA")

asyncio.run(main())
