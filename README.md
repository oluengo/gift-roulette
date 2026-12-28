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
- **Private by design**: the pairings are never shown; the organizer only sees them by opening the participants' links.
- **Link + PIN** for every participant: the assignment is encrypted inside the link itself; the PIN is random and sent in a separate message.
- **"Seen" badge**: the organizer sees, live, who has already opened their link with the right PIN (also counted in *My draws*).
- **WhatsApp shortcuts**: send the link and the PIN as two separate messages in one tap each.
- **Budget currency**: ⚡ sats (default), ₿ BTC, € EUR, $ USD or £ GBP; amounts are shown in each participant's locale format.
- **Exclusions**: couples or housemates who shouldn't draw each other (one-way or both ways).
- **Expiry**: links stop revealing the result after the event date + N days (max. 60).
- **My draws (Nostr)**: sign in with your npub to save your draws encrypted to yourself, reopen them from any device, resend links/PINs, see RSVPs and delete them. Max. **5 active draws** per organizer; they expire on their own.
- **Nostr (optional)**: participants with an npub also get a private NIP-17 message and can RSVP.
- **Support**: Lightning and Bitcoin tip buttons in the footer (open the wallet and copy the address).
- **Languages**: Spanish, Catalan and English. Participants see the organizer's language by default.
- **Light / dark theme**, follows the system and can be toggled.
- Single static `index.html`.

## How it works

### Organizer (`/`)

1. Pick a mode, then enter the event name, date, budget and, optionally, your phone for RSVPs.
2. Add participants: name plus a phone number, an npub or both (at least one is required).
3. Add exclusions if needed and press **Draw names**.
4. Send each person their link and, separately, their PIN.

Don't close the page until every link is sent: nothing is saved, so closing it means drawing again.

### My draws (optional, Nostr)

Sign in with a Nostr extension or a `bunker://` remote signer at the top of the page. Every draw is then saved to your relays, encrypted to your own key (NIP-44), so only you can read it. Each entry shows the date, number of people, RSVPs and days left, with **Open** and **Delete** actions.

- **Open** restores the form and the results, so you can resend links and PINs or draw again. Drawing again replaces the same entry.
- **Delete** blanks the entry and sends a NIP-09 deletion request for it and for its calendar event.
- Up to 5 active draws at a time. Expired ones disappear automatically (NIP-40).

Without signing in, nothing is saved anywhere: close the page and the draw is gone (the links you sent keep working). The only thing published is the empty "Seen" notice when someone opens their link with the right PIN.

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
| Saved draws | Kind `30078` (NIP-78), content NIP-44-encrypted to the organizer's own key, with NIP-40 expiration |
| "Seen" notice | Each link carries a one-time key; with the right PIN the page publishes an empty, expiring event signed with it. No names, nothing linking it to the draw; only the organizer knows whose key it is |
| Public Nostr data | Event title, date and budget, plus the npubs of people who RSVP. Never participant names. |

**Limitations**

- The organizer runs the draw in their own browser. The pairings are never shown, but the organizer holds every link and PIN, so they could open them. The trust model is the same as drawing names from a hat.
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
| Saved draws | `30078` app data (NIP-78), tag `t: gift-roulette`, encrypted to self |
| Seen | `30078` with `d: seen`, empty content, signed by the participant's one-time key |
| Draw number | `draw` tag on the calendar event and on each assignment message; the event page shows only the current draw |
| Deletion | `5` (NIP-09) for saved draws and their calendar event |
| DM relays | Read from the recipient's `10050` list when available |

**Organizer signers**: NIP-07 browser extension (Alby, nos2x…) or NIP-46 remote signer (`bunker://`, e.g. nsec.app or Amber). If you don't sign in but some participants have an npub, a throwaway key is used to send their messages.

**Default relays**: `relay.damus.io`, `nos.lol`, `relay.primal.net` (editable under *Advanced options*).

Some relays require NIP-42 authentication to read DMs. If the assignment doesn't show up on the event page, it is still in the participant's Nostr client (Amethyst, 0xchat…).

## Support

If Gift Roulette was useful to you, you can send a tip:

- ⚡ Lightning: `oluengo@rizful.com`
- ₿ Bitcoin: `bc1pnvdct6hfnh67p7dcg2e5mdveyz8jlxuzv4yflkxqccc72qkuc8ls8raspa`

## Deploy

1. Fork or clone this repository.
2. *Settings → Pages → Source: Deploy from a branch → `main` / root*.
3. Open `https://<user>.github.io/gift-roulette/`.

Any static host works: Netlify, Cloudflare Pages, or even opening `index.html` locally. Web Crypto needs HTTPS or `localhost`.

## Dependencies

Everything is served from this repo: no CDNs, no build step for the page.

- [`nostr-tools`](https://github.com/nbd-wtf/nostr-tools) 2.26.1 (Unlicense), bundled in `vendor/` together with its NIP-46 module. How to rebuild: `vendor/README.md`.
- [Bricolage Grotesque](https://github.com/ateliertriay/bricolage) (SIL OFL 1.1) in `fonts/`, latin and latin-ext only. If it fails to load, the system font is used.

**Content Security Policy:** scripts only from the page itself (`'self'`) plus the SHA-256 hash of the inline script; WebSocket connections to relays (`wss:`); no third-party hosts. After editing the inline script, run `python3 tools/update-csp.py` to refresh the hash (the tests fail if it is stale).

## Tests

Browser tests with an in-memory Nostr relay live in `tests/` (see `tests/README.md`): the draw itself, exclusions, repeated draws, "Seen", texts and the CSP.

## License

[MIT](LICENSE). Vendored libraries and the font keep their own licences (see `vendor/README.md` and `fonts/OFL.txt`).

## Browser storage

None. No cookies, no `localStorage`. Language follows the browser (or the organizer's, for participants), theme follows the system, and the currency defaults to sats; all can be changed on the page.
