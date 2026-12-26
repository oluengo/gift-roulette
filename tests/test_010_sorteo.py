"""GRO-010: the draw itself (nobody gets themselves, exclusions hold, impossible cases are reported),
plus: no third-party requests, CSP hash matches the inline script, Bitcoin tip, LICENSE."""
import asyncio, base64, hashlib, re
from lib import *

CHECK = """() => {
  const rnd = n => Math.floor(Math.random() * n);
  // brute force: is there any valid assignment? (n <= 7)
  const solvable = (n, F) => { const used = Array(n).fill(false);
    const go = k => { if (k === n) return true; for (let r = 0; r < n; r++) { if (used[r] || r === k || F.has(k + '>' + r)) continue; used[r] = true; if (go(k + 1)) return true; used[r] = false; } return false; };
    return go(0); };
  let ok = 0, nulls = 0, wrong = [];
  for (let trial = 0; trial < 3000; trial++) {
    const n = 3 + rnd(5), F = new Set(), m = rnd(n * 2);
    for (let i = 0; i < m; i++) { const a = rnd(n), b = rnd(n); if (a !== b) F.add(a + '>' + b); }
    const res = drawPairs(n, F), can = solvable(n, F);
    if (!res) { nulls++; if (can) wrong.push(['null but solvable', n, [...F]]); continue; }
    if (!can) { wrong.push(['result but unsolvable', n, [...F]]); continue; }
    const tos = new Set(res);
    if (tos.size !== n) wrong.push(['not a permutation', n, res]);
    res.forEach((to, i) => { if (to === i) wrong.push(['self', n, res]); if (F.has(i + '>' + to)) wrong.push(['forbidden', n, res, [...F]]); });
    ok++;
  }
  return {ok, nulls, wrong: wrong.slice(0, 5), nwrong: wrong.length};
}"""

async def main():
    ok = True
    async with browser(8797) as ctx:
        pg = await ctx.new_page(); await pg.goto(ctx.url); await pg.wait_for_timeout(500)
        r = await pg.evaluate(CHECK)
        ok &= report("3000 random draws: no self, exclusions respected, impossible ⇔ null", r["nwrong"] == 0,
                     f"{r['ok']} valid, {r['nulls']} impossible, errors: {r['wrong']}")
        # impossible in the UI: 3 people, Ana and Bob both excluded from each other -> both must give to Carl
        await fill_people(pg, [("Ana", "611000001", ""), ("Bob", "611000002", ""), ("Carl", "611000003", "")])
        while await pg.locator("#people .row").count() > 3: await pg.locator("#people .row").last.locator(".x").click()
        await pg.click("#addEx"); await pg.select_option("#excl .ea", label="Ana"); await pg.select_option("#excl .eb", label="Bob")
        await pg.click("#draw"); await pg.wait_for_timeout(600)
        msg = await pg.inner_text("#drawMsg") + " " + await pg.evaluate("[...document.querySelectorAll('.ferr')].map(e=>e.textContent).join(' ')")
        ok &= report("impossible exclusions: the page says so and does not draw",
                     await pg.evaluate("document.querySelector('#results').classList.contains('hidden')") and "posible" in msg, msg.strip())
        # full flow with Nostr, then check nothing was requested from third parties
        p2 = await ctx.new_page(); await p2.add_init_script(shim(SK_ORG)); await p2.goto(ctx.url)
        await p2.click("#myExt"); await p2.wait_for_selector("#myList:not(.hidden) #myNew", timeout=20000)
        await fill_people(p2, [("Ana", "611000001", NP_ANA), ("Bob", "611000002", ""), ("Carl", "611000003", ""), ("Dan", "611000004", "")])
        await p2.fill("#title", "CSP"); await p2.fill("#date", FUTURE); await click_draw(p2)
        name, pin, url = (await links(p2))[0]
        await reveal(ctx, url, pin)
        fonts = await pg.evaluate("document.fonts.check('700 16px \"Bricolage Grotesque Variable\"')")
        ok &= report("no requests to third parties (fonts and nostr-tools from the repo)", not ctx.external, str(ctx.external[:5]))
        ok &= report("font served locally and usable", fonts)
        # with the real CSP: page loads, Nostr library loads, a participant link opens, no violations
        csp_errors = []
        p3 = await ctx.strict.new_page(); p3.on("console", lambda m: ("Content Security Policy" in m.text or "Refused" in m.text) and csp_errors.append(m.text))
        await p3.goto(url); await p3.fill("#pin", pin); await p3.click("#unlock"); await p3.wait_for_timeout(4000)
        shown = await p3.evaluate("document.querySelector('#pTo').textContent")
        lib_ok = await p3.evaluate("import('./vendor/nostr-tools.js').then(m => typeof m.finalizeEvent === 'function')")
        ok &= report("real CSP: participant link works and nostr-tools loads, no violations", bool(shown) and lib_ok and not csp_errors, str(csp_errors[:2]))
        # organizer with the real CSP: sign in, draw with an npub (calendar event, DM, saved draw, seen watcher)
        org_err = []
        p4 = await ctx.strict.new_page(); await p4.add_init_script(shim(SK_ORG))
        p4.on("console", lambda m: ("Content Security Policy" in m.text or "Refused" in m.text) and org_err.append(m.text))
        await p4.goto(ctx.url); await p4.click("#myExt"); await p4.wait_for_selector("#myList .item, #myList #myNew", timeout=20000)
        rows = p4.locator("#people .row")
        for i, (n, ph, np) in enumerate([("Ana", "611000001", NP_ANA), ("Bob", "611000002", ""), ("Carl", "611000003", ""), ("Dan", "611000004", "")]):
            await rows.nth(i).locator(".pn").fill(n); await rows.nth(i).locator(".pp").fill(ph); await rows.nth(i).locator(".pk").fill(np)
        await p4.fill("#title", "CSP 2"); await p4.fill("#date", FUTURE); await p4.click("#draw")
        await p4.locator("#drawMsg .msg").wait_for(timeout=60000)
        dm = await p4.inner_text("#drawMsg"); await p4.wait_for_timeout(500)
        bunker = await p4.evaluate("import('./vendor/nostr-tools-nip46.js').then(m => typeof m.BunkerSigner === 'function')")
        ok &= report("real CSP: organizer draw with Nostr and NIP-46 module load, no violations", "✓" in dm and bunker and not org_err, dm + " " + str(org_err[:2]))
        # Bitcoin tip
        href = await pg.get_attribute("#tipBtc", "href"); vis = await pg.is_visible("#tipBtc")
        ok &= report("Bitcoin tip visible with the homepage address", vis and href == "bitcoin:bc1pnvdct6hfnh67p7dcg2e5mdveyz8jlxuzv4yflkxqccc72qkuc8ls8raspa", href)
    html = open(ROOT + "/index.html", encoding="utf-8").read()
    script = re.findall(r"<script>(.*?)</script>", html, re.S)
    h = "sha256-" + base64.b64encode(hashlib.sha256(script[0].encode()).digest()).decode()
    ok &= report("CSP hash matches the inline script (run tools/update-csp.py after edits)", f"'{h}'" in html)
    ok &= report("no CDN references left", not re.search(r"esm\.sh|jsdelivr|unpkg|cdnjs", html))
    lic = open(ROOT + "/LICENSE", encoding="utf-8").read()
    ok &= report("LICENSE is MIT", lic.startswith("MIT License") and "Gift Roulette contributors" in lic)
    print("RESULT", "OK" if ok else "FALLA")

asyncio.run(main())
