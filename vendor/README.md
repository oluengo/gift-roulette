# Vendored libraries

Served from this repo so the page loads nothing from third-party CDNs (see the CSP in `index.html`).

| File | Source | Version | Licence |
|---|---|---|---|
| `nostr-tools.js` | [nostr-tools](https://github.com/nbd-wtf/nostr-tools) `lib/esm/index.js`, bundled | 2.26.1 | Unlicense |
| `nostr-tools-nip46.js` | nostr-tools `lib/esm/nip46.js` (NIP-46 remote signer), bundled | 2.26.1 | Unlicense |

Rebuild:

```sh
npm i nostr-tools@2.26.1 esbuild
npx esbuild node_modules/nostr-tools/lib/esm/index.js --bundle --format=esm --minify --legal-comments=eof --outfile=vendor/nostr-tools.js
npx esbuild node_modules/nostr-tools/lib/esm/nip46.js --bundle --format=esm --minify --legal-comments=eof --outfile=vendor/nostr-tools-nip46.js
```

The font lives in `fonts/` (Bricolage Grotesque, SIL OFL 1.1, from `@fontsource-variable/bricolage-grotesque` 5.3.1; latin and latin-ext only).
