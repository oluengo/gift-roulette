# Tests

Browser tests (Playwright, headless Chromium) against `index.html`, with an in-memory Nostr relay and a fake NIP-07 signer. No network needed.

| Test | Checks |
|---|---|
| `test_005_exclusiones.py` | Exclusions survive renaming (200 draws), incomplete exclusions block the draw, duplicate names ignore case and extra spaces |
| `test_006_repetir.py` | After drawing again six times, the Nostr event page shows the latest assignment |
| `test_007_textos.py` | `00` phone prefix, past dates blocked next to the field, "don't close" only when not saved, accessible labels translated, no buttons inside links |
| `test_011_visto.py` | "Seen" badge: set only with the right PIN, live update, from the Nostr event page too, counted in "My draws", no names in public events |

## Setup

```sh
pip install playwright && python -m playwright install chromium
npm i nostr-tools@2.26.1 esbuild
mkdir -p tests/vendor
npx esbuild node_modules/nostr-tools/lib/esm/index.js --bundle --format=esm --outfile=tests/vendor/nt.js
npx esbuild node_modules/nostr-tools/lib/esm/nip46.js --bundle --format=esm --outfile=tests/vendor/nt46.js
```

## Run

```sh
cd tests && for t in test_*.py; do python "$t"; done
```

Each test prints `PASS`/`FAIL` lines and `RESULT OK` at the end.
