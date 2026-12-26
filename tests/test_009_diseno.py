"""GRO-009: layout and mobile — draw first and «My draws» folded and neutral, sign-in order,
full-width draw button, errors next to their field, tab icon and share preview."""
import asyncio, re, os
from lib import *

async def mobile_page(ctx, nostr):
    m = await ctx.browser.new_context(is_mobile=True, has_touch=True, viewport={"width": 390, "height": 800}, bypass_csp=True, locale="es-ES")
    await m.route(re.compile(r"^https?://(?!localhost[:/]).*"), lambda r: r.abort())
    pg = await m.new_page()
    if nostr: await pg.add_init_script(shim(SK_ORG))
    await pg.goto(ctx.url); await pg.wait_for_timeout(1200)
    return m, pg

async def main():
    ok = True
    async with browser(8798) as ctx:
        pg = await ctx.new_page(); await pg.goto(ctx.url); await pg.wait_for_timeout(1200)
        # 1) folded, neutral, before the form but only one line
        folded = await pg.evaluate("!document.querySelector('#mine').open")
        h = await pg.evaluate("document.querySelector('#mine').getBoundingClientRect().height")
        primary = await pg.evaluate("document.querySelectorAll('#mine .btn.primary').length")
        ok &= report("«My draws» folded by default, one line, no primary-colour buttons", folded and h < 70 and primary == 0, f"open={not folded} height={h:.0f}px primary={primary}")
        # 2) no extension -> only the bunker field
        ext_vis = await pg.evaluate("!document.querySelector('#myExt').classList.contains('hidden')")
        box_vis = await pg.evaluate("!document.querySelector('#myBunkerBox').classList.contains('hidden')")
        ok &= report("no extension: extension button hidden, bunker field shown", not ext_vis and box_vis)
        m, mp = await mobile_page(ctx, nostr=True)
        order = await mp.evaluate("[...document.querySelector('#myLogin .signin').children].filter(b => !b.classList.contains('hidden')).map(b => b.id)")
        ok &= report("mobile with extension: Bunker first", order == ["myBunkerBtn", "myExt"], str(order))
        await m.close()
        p2 = await ctx.new_page(); await p2.add_init_script(shim(SK_ORG)); await p2.goto(ctx.url); await p2.wait_for_timeout(1200)
        order = await p2.evaluate("[...document.querySelector('#myLogin .signin').children].filter(b => !b.classList.contains('hidden')).map(b => b.id)")
        ok &= report("desktop with extension: extension first", order == ["myExt", "myBunkerBtn"], str(order))
        # 3) full-width draw button
        w = await pg.evaluate("(() => { const b = document.querySelector('#draw'); return [b.getBoundingClientRect().width, b.parentElement.getBoundingClientRect().width]; })()")
        ok &= report("draw button full width", abs(w[0] - w[1]) < 1, str(w))
        # 4) errors next to the field
        await fill_people(pg, [("Ana", "611000001", ""), ("Bob", "", ""), ("Carl", "611000003", ""), ("Dan", "611000004", "")])
        await click_draw(pg)
        pe = await pg.evaluate("[document.querySelector('#peopleErr').textContent, document.querySelector('#drawMsg').textContent]")
        ok &= report("missing contact: message under the participants list, not by the button", "Bob" in pe[0] and not pe[1], str(pe))
        await pg.locator("#people .row").nth(1).locator(".pp").fill("611000002")
        await pg.click("#addEx"); await pg.select_option("#excl .ea", label="Ana"); await click_draw(pg)
        ex = await pg.evaluate("[document.querySelector('#exclErr').textContent, document.querySelector('#peopleErr').classList.contains('hidden')]")
        ok &= report("incomplete exclusion: message under the exclusions; previous error cleared", bool(ex[0]) and ex[1], str(ex))
        await pg.locator("#excl .row .x").click()
        await pg.click('.seg button[data-lang="en"]'); await pg.fill("#date", "2020-01-01"); await click_draw(pg)
        de = await pg.inner_text("#dateErr")
        ok &= report("past date: under the date field, and translated", "passed" in de, de)
        # 5) icon, description, share preview
        head = await pg.evaluate("""Object.fromEntries(['link[rel=icon]','link[rel=apple-touch-icon]','meta[name=description]','meta[property="og:image"]','meta[property="og:title"]','meta[name="twitter:card"]']
                                  .map(s => [s, (document.querySelector(s) || {}).href || (document.querySelector(s) || {}).content || null]))""")
        ok &= report("tab icon, description and share tags present", all(head.values()), str(head))
        for f in ["favicon.svg", "apple-touch-icon.png", "og.png"]:
            r = await pg.request.get(ctx.url.replace("index.html", f))
            ok &= report(f"{f} served", r.ok, str(r.status))
        robots = await pg.evaluate("(document.querySelector('meta[name=robots]') || {}).content")
        ok &= report("noindex kept (decided 26-12-2026)", robots == "noindex")
    print("RESULT", "OK" if ok else "FALLA")

asyncio.run(main())
