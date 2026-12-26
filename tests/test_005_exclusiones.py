"""GRO-005: excluir Ana–Bob, cambiar Ana por «Ana M» y sortear 200 veces: Ana M nunca debe regalar a Bob (ni al revés).
También: exclusión incompleta -> no se sortea y se avisa; nombres con espacios dobles cuentan como repetidos."""
import asyncio
from lib import *

PEOPLE = [("Ana", "611000001", ""), ("Bob", "611000002", ""), ("Carl", "611000003", ""), ("Dan", "611000004", "")]

# Devuelve, con el código de la página tal cual, el conjunto de prohibiciones que usaría el sorteo y las parejas de 200 sorteos.
PROBE = """() => {
  if (typeof readDraw === 'function') {                       // código nuevo
    const r = readDraw();
    if (r.err) return {err: r.err};
    const pairs = [];
    for (let k = 0; k < 200; k++) { const res = drawPairs(r.rows.length, r.forbidden); pairs.push(res.map((to, i) => [r.rows[i].name, r.rows[to].name])); }
    return {pairs};
  }
  // código antiguo: misma lógica que doDraw()
  const rows = $$('#people .row').map(r => ({name: r.querySelector('.pn').value.trim()})).filter(p => p.name);
  const idx = Object.fromEntries(rows.map((p, i) => [p.name, i])); const forbidden = new Set();
  $$('#excl .row').forEach(r => { const a = r.querySelector('.ea').value, b = r.querySelector('.eb').value;
    if (!a || !b || a === b || !(a in idx) || !(b in idx)) return;
    forbidden.add(idx[a] + '>' + idx[b]); if (r.querySelector('.em').checked) forbidden.add(idx[b] + '>' + idx[a]); });
  const pairs = [];
  for (let k = 0; k < 200; k++) { const res = drawPairs(rows.length, forbidden); pairs.push(res.map((to, i) => [rows[i].name, rows[to].name])); }
  return {pairs, selects: $$('#excl select').map(s => s.value)};
}"""

async def main():
    ok = True
    async with browser(8791) as ctx:
        pg = await ctx.new_page(); await pg.goto(ctx.url)
        await fill_people(pg, PEOPLE)
        await pg.click("#addEx")
        # elegir por la etiqueta visible (sirve con valor = nombre o = id interno)
        await pg.select_option("#excl .ea", label="Ana"); await pg.select_option("#excl .eb", label="Bob")
        await pg.locator("#people .row").nth(0).locator(".pn").fill("Ana M")     # cambio de nombre
        r = await pg.evaluate(PROBE)
        if "err" in r: ok &= report("200 sorteos tras renombrar", False, "readDraw devolvió " + r["err"])
        else:
            bad = sum(1 for d in r["pairs"] for a, b in d if {a, b} == {"Ana M", "Bob"})
            ok &= report("200 sorteos tras renombrar: Ana M y Bob nunca emparejados", bad == 0,
                         f"{bad} emparejamientos prohibidos" + (f"; selects tras renombrar = {r.get('selects')}" if r.get("selects") is not None else ""))
            labels = await pg.evaluate("[...document.querySelectorAll('#excl select')].map(s => s.options[s.selectedIndex].text)")
            ok &= report("la exclusión sigue mostrando el nombre nuevo", labels == ["Ana M", "Bob"], str(labels))

        # exclusión incompleta -> no sortear
        await pg.click("#addEx")
        await pg.locator("#excl .row").nth(1).locator(".ea").select_option(label="Carl")
        msg = await click_draw(pg)
        blocked = await pg.evaluate("document.querySelector('#results').classList.contains('hidden')")
        ok &= report("exclusión incompleta: no se sortea y se avisa", blocked and "exclusi" in msg.lower(), msg)
        await pg.locator("#excl .row").nth(1).locator(".x").click()

        # espacios dobles = mismo nombre
        await pg.locator("#people .row").nth(2).locator(".pn").fill("Ana  M")
        msg = await click_draw(pg)
        blocked = await pg.evaluate("document.querySelector('#results').classList.contains('hidden')")
        ok &= report("«Ana M» y «Ana  M» cuentan como repetidos", blocked and ("llaman" in msg.lower() or "repet" in msg.lower()), msg)
        # exclusiones guardadas (por nombre) al abrir un sorteo de «Mis sorteos»: se recuperan en su fila
        await pg.locator("#people .row").nth(2).locator(".pn").fill("Carl")
        await pg.evaluate("exRow(['ana m', 'Dan', false])")
        lab = await pg.evaluate("(() => { const r = [...document.querySelectorAll('#excl .row')].pop(); return [...r.querySelectorAll('select')].map(s => s.options[s.selectedIndex].text).concat(r.querySelector('.em').checked); })()")
        ok &= report("exclusión guardada por nombre se recupera al abrir", lab == ["Ana M", "Dan", False], str(lab))
    print("RESULT", "OK" if ok else "FALLA")

asyncio.run(main())
