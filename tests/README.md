# Tests

Browser tests (Playwright, headless Chromium) against `index.html`, with an in-memory Nostr relay and a fake NIP-07 signer. No network needed.

| Test | Checks |
|---|---|
| `test_005_exclusiones.py` | Exclusions survive renaming (200 draws), incomplete exclusions block the draw, duplicate names ignore case and extra spaces |
| `test_006_repetir.py` | After drawing again six times, the Nostr event page shows the latest assignment |
| `test_007_textos.py` | `00` phone prefix, past dates blocked next to the field, "don't close" only when not saved, accessible labels translated, no buttons inside links |
| `test_009_diseno.py` | Layout: «My draws» folded and neutral, sign-in order (mobile Bunker first, extension only if present), full-width draw button, errors next to their field, tab icon and share preview |
| `test_010_sorteo.py` | 3000 random draws (no self, exclusions respected, impossible ⇔ reported), no third-party requests, real CSP with and without Nostr, CSP hash up to date, Bitcoin tip, LICENSE |
| `test_011_visto.py` | "Seen" badge: set only with the right PIN, live update, from the Nostr event page too, counted in "My draws", no names in public events |
| `test_012_textos.py` | Header and participant footer say the draw is encrypted and that opening a link sends a nameless "seen" notice, in the three languages; no "nothing is stored" left |

## Setup

```sh
pip install playwright && python -m playwright install chromium
```

The page's own `vendor/nostr-tools.js` is used, so nothing else is needed. All third-party network requests are blocked during the tests.

## Run

```sh
cd tests && for t in test_*.py; do python "$t"; done
```

Each test prints `PASS`/`FAIL` lines and `RESULT OK` at the end.
