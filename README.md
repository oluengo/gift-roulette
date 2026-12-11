# 🎁 Gift Roulette

A Secret Santa draw that runs entirely in the browser: no server, no database, no sign-up.
Optional [Nostr](https://nostr.com) integration for private delivery and RSVPs.

> **ES** · Sorteo de amigo invisible 100 % en el navegador, sin servidor ni registro. Opcionalmente, entrega por Nostr.
> **CA** · Sorteig d'amic invisible 100 % al navegador, sense servidor ni registre. Opcionalment, lliurament per Nostr.

**Live:** https://oluengo.github.io/gift-roulette/

## Features

- **Two modes**
  - **Classic**: a real gift with a budget.
  - **Pongo**: the most absurd, useless gift possible, at a token price. Cheekier copy and its own colour palette.
- **Private by design**: the organizer runs the draw but never sees the pairings.
- **Link + PIN** for every participant: the assignment is encrypted inside the link itself; the PIN is random and sent in a separate message.
- **WhatsApp shortcuts**: send the link and the PIN as two separate messages in one tap each.
- **Budget currency**: € / $ / £ selector; amounts are shown in each participant's locale format.
- **Exclusions**: couples or housemates who shouldn't draw each other (one-way or both ways).
- **Expiry**: links stop revealing the result after the event date + N days (max. 60).
- **Nostr (optional)**: participants with an npub also get a private NIP-17 message and can RSVP.
- **Languages**: Spanish, Catalan and English. Participants see the organizer's language by default.
- **Light / dark theme**, follows the system and can be toggled.
- Single static `index.html`.

## How it works

### Organizer (`/`)

1. Pick a mode, then enter the event name, date, budget and, optionally, your phone for RSVPs.
2. Add participants: name, optional phone, optional npub.
3. Add exclusions if needed and press **Draw names**.
4. Send each person their link and, separately, their PIN.

Don't close the page until every link is sent: nothing is saved, so closing it means drawing again.

### Participant (`/#<payload>`)

Opens their link, enters the PIN and sees who they're buying for, with the date and budget. They can reopen it as many times as they like and RSVP on WhatsApp.

### Nostr event page (`/#n=<naddr>`)

Shows the event and the list of RSVPs. Participants sign in with their Nostr account to see their assignment and RSVP.

## Privacy and security

| What | How |
|---|---|
| Assignment in the link | AES-GCM 256, key derived from the PIN with PBKDF2-SHA256 (250,000 iterations) |
| Where the data lives | In the URL fragment (`#…`), which browsers never send to the server |
| PIN | 4 random digits (`crypto.getRandomValues`), sent separately from the link |
| Nostr assignment | NIP-17 private message (NIP-44 encryption + NIP-59 gift wrap): only the recipient can read it, and the sender and timestamp are hidden |
| Public Nostr data | Event title, date and budget, plus the npubs of people who RSVP. Never participant names. |

**Limitations**

- The organizer runs the draw in their own browser. The pairings are never shown, but in theory they could be extracted. The trust model is the same as drawing names from a hat.
- A 4-digit PIN stops casual snooping (for example a forwarded link). Someone with time and the link could try every combination.
- Expiry is *soft*: the encrypted data stays in the link; the page simply stops revealing it.
- NIP-40 expiration depends on each relay honouring it.

## Nostr details

| Purpose | Kind / NIP |
|---|---|
| Event | `31922` date-based calendar event (NIP-52), tags `t: amigoinvisible` and `t: classic\|pongo` |
| Assignment | `14` rumor → `13` seal → `1059` gift wrap (NIP-17 / NIP-59) |
| RSVP | `31925` (NIP-52) |
| Expiry | `expiration` tag (NIP-40) on every event |
| DM relays | Read from the recipient's `10050` list when available |

**Organizer signers**: NIP-07 browser extension (Alby, nos2x…), NIP-46 remote signer (`bunker://`, e.g. nsec.app or Amber), or a temporary key (no account needed).

**Default relays**: `relay.damus.io`, `nos.lol`, `relay.primal.net` (editable).

Some relays require NIP-42 authentication to read DMs. If the assignment doesn't show up on the event page, it is still in the participant's Nostr client (Amethyst, 0xchat…).

## Deploy

1. Fork or clone this repository.
2. *Settings → Pages → Source: Deploy from a branch → `main` / root*.
3. Open `https://<user>.github.io/gift-roulette/`.

Any static host works: Netlify, Cloudflare Pages, or even opening `index.html` locally. Web Crypto needs HTTPS or `localhost`.

## Dependencies

Loaded from CDNs, with no build step:

- [`nostr-tools`](https://github.com/nbd-wtf/nostr-tools) 2.26.1 via esm.sh, loaded **only** when Nostr is used.
- [Bricolage Grotesque](https://fontsource.org/fonts/bricolage-grotesque) via jsDelivr. If it fails to load, the system font is used.

## Browser storage

Only UI preferences are kept in `localStorage`: language, theme and last mode used. Participants and results are never stored.
