"""Shared helpers for the browser tests: in-memory Nostr relay, fake NIP-07 signer, local web server."""
import asyncio, json, re, subprocess, time, os, sys
from contextlib import asynccontextmanager
from playwright.async_api import async_playwright

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.environ.get("GR_ROOT", os.path.dirname(HERE))   # folder with the index.html under test (default: repo root)
SK_ANA = "33d5ce3c0d624dc907ac4122def38ef273208be8c40d241d125e247da3181897"
NP_ANA = "npub12gzvftqmaqqtkt6gr7mzsle93mf5v02raaydq2vv9wl3hgf3pstqhsvqqu"
NP_BEA = "npub162l89cr77aluje4f75kvy0na3zl4lmek2x7t0hmjz4v7e3xuyz0sdh8lgy"
SK_ORG = "c65dda246eb98f2f26ab7ee1accf7abd7f964bcca2103b732d20c136eebdafe8"
FUTURE = "2030-01-15"

def shim(sk):
    return """
window.nostr = (()=>{ const L='/vendor/nostr-tools.js'; const sk=Uint8Array.from('%s'.match(/../g).map(h=>parseInt(h,16)));
 const N=()=>import(L);
 return { getPublicKey: async()=> (await N()).getPublicKey(sk), signEvent: async e=>(await N()).finalizeEvent(e,sk),
  nip44:{ encrypt: async(pk,t)=>{const n=await N(); return n.nip44.encrypt(t,n.nip44.getConversationKey(sk,pk))},
          decrypt: async(pk,c)=>{const n=await N(); return n.nip44.decrypt(c,n.nip44.getConversationKey(sk,pk))} } } })();
""" % sk

class Relay:
    """Relay en memoria: guarda en orden de llegada (así el primero que coincide es el más antiguo)."""
    def __init__(self): self.store = {}; self.subs = []   # subs: [ws, sid, filtros] abiertas (como un relay real, recibe lo nuevo)
    @staticmethod
    def match(ev, f):
        if "ids" in f and ev["id"] not in f["ids"]: return False
        if "kinds" in f and ev["kind"] not in f["kinds"]: return False
        if "authors" in f and ev["pubkey"] not in f["authors"]: return False
        if "since" in f and ev["created_at"] < f["since"]: return False
        if "until" in f and ev["created_at"] > f["until"]: return False
        for k, v in f.items():
            if k.startswith("#"):
                vals = [t[1] for t in ev["tags"] if t and t[0] == k[1:] and len(t) > 1]
                if not any(x in v for x in vals): return False
        return True
    def handler(self, ws):
        def on(m):
            msg = json.loads(m)
            if msg[0] == "EVENT":
                ev = msg[1]; self.store[ev["id"]] = ev; ws.send(json.dumps(["OK", ev["id"], True, ""]))
                for w, sid, fs in list(self.subs):
                    if any(self.match(ev, f) for f in fs):
                        try: w.send(json.dumps(["EVENT", sid, ev]))
                        except Exception: pass
            elif msg[0] == "REQ":
                sid = msg[1]
                for ev in list(self.store.values()):
                    if any(self.match(ev, f) for f in msg[2:]): ws.send(json.dumps(["EVENT", sid, ev]))
                ws.send(json.dumps(["EOSE", sid]))
                self.subs.append([ws, sid, msg[2:]])
            elif msg[0] == "CLOSE":
                self.subs = [x for x in self.subs if not (x[0] is ws and x[1] == msg[1])]
        ws.on_message(on)


@asynccontextmanager
async def browser(port=8790, root=None, locale="es-ES", viewport=None):
    srv = subprocess.Popen(["python3", "-m", "http.server", str(port), "-d", root or ROOT], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    time.sleep(0.8)
    try:
        async with async_playwright() as p:
            b = await p.chromium.launch()
            # bypass_csp: Playwright's own helpers evaluate strings, which the page's CSP forbids.
            # ctx.strict is a second context with the real CSP, for checks that must honour it.
            ctx = await b.new_context(locale=locale, viewport=viewport or {"width": 1100, "height": 900}, bypass_csp=True)
            strict = await b.new_context(locale=locale)
            relay = Relay()
            external = []                      # any http(s) request outside localhost is blocked and recorded
            async def block(route):
                external.append(route.request.url); await route.abort()
            await ctx.route(re.compile(r"^https?://(?!localhost[:/]).*"), block)
            await ctx.route_web_socket(re.compile(r"wss://.*"), relay.handler)
            ctx.external = external
            await strict.route(re.compile(r"^https?://(?!localhost[:/]).*"), block)
            await strict.route_web_socket(re.compile(r"wss://.*"), relay.handler)
            ctx.strict = strict
            ctx.url = f"http://localhost:{port}/index.html"
            ctx.relay = relay
            yield ctx
            await b.close()
    finally:
        srv.terminate()

async def fill_people(pg, people):
    """people: [(nombre, móvil, npub)]; añade filas si hacen falta."""
    rows = pg.locator("#people .row")
    while await rows.count() < len(people): await pg.click("#addPerson")
    for i, (n, ph, np) in enumerate(people):
        await rows.nth(i).locator(".pn").fill(n); await rows.nth(i).locator(".pp").fill(ph); await rows.nth(i).locator(".pk").fill(np)

async def sign_in(pg):
    """Opens the folded «My draws» panel and signs in with the fake extension."""
    await pg.evaluate("document.querySelector('#mine').open = true")
    await pg.locator("#myExt").wait_for(state="visible", timeout=5000)
    await pg.click("#myExt")

async def messages(pg):
    """General message next to the button plus every visible field error."""
    return await pg.evaluate("[document.querySelector('#drawMsg').textContent, ...[...document.querySelectorAll('.ferr:not(.hidden)')].map(e => e.textContent)].filter(Boolean).join(' | ')")

async def click_draw(pg):
    await pg.click("#draw")
    await pg.wait_for_function("!document.querySelector('#draw').disabled && (document.querySelector('#drawMsg').textContent.length > 0 || document.querySelector('.ferr:not(.hidden)'))", timeout=90000)
    return await messages(pg)

async def reveal(ctx, url, pin):
    """Abre un enlace de participante con su PIN y devuelve el nombre asignado."""
    p = await ctx.new_page(); await p.goto(url)
    await p.fill("#pin", pin); await p.click("#unlock"); await p.wait_for_selector("#pShow:not(.hidden)", timeout=30000)
    name = await p.inner_text("#pTo"); await p.close(); return name

async def links(pg):
    """[(nombre, pin, url)] desde la tabla de resultados (botón Copiar mensaje -> texto en el portapapeles no accesible; se lee de los enlaces wa.me)."""
    return await pg.evaluate("""() => [...document.querySelectorAll('#resBody tr')].map(tr => {
      const name = tr.querySelector('b').textContent, pin = tr.querySelector('.pin').textContent;
      const a = [...tr.querySelectorAll('a')].map(a => decodeURIComponent(a.href)).find(h => h.includes('http://localhost'));
      const url = a ? a.split(/\\s/).find(x => x.startsWith('http://localhost')) : null;
      return [name, pin, url]; })""")

def report(title, ok, detail=""):
    print(("PASS " if ok else "FAIL ") + title + (" — " + detail if detail else ""))
    return ok
