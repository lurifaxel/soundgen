# A hosted phone page that connects straight to the Mac

## Status
Accepted, 2026-12-31. axel asked to try a server, on their Vercel account. The Mac's own page stays as it was.

## Context
The Mac signs its own certificate, so the phone warns before the page may use the microphone.
[ADR 0009](0009-user-mode.md) preferred a real certificate per install, because the page and server would not
change. That needs a domain and a service that issues certificates, and some routers refuse the names.

## Decision
The page is also published on Vercel, which has a trusted certificate on a free `vercel.app` address.
`web_phone.py --hosted <address>` connects it straight to the Mac with WebRTC data channels.

- `phone/hosted/`: the Vercel project. The page is the Mac's own (`phone/web/`) with `link.js` swapped.
- `api/pair.js` holds one sealed note per room and side for a minute, in Vercel's runtime cache, so there is no
  database to set up.
- The phone makes the offer, so the address the Mac shows stays the same across reloads and restarts.
- The address ends in `#k=<secret>`, which is not sent to any server. Offer and answer are sealed with it
  (AES-GCM), so the site's server can neither read them nor put itself in the middle.
- No STUN or TURN server, and only local network addresses in the offer and answer, so sound is never relayed.
  Where there is no direct route, the page says so and does not connect.
- The Mac's end is `phone/web/hosted.py`, using `aiortc`. It writes into the same server state as the local page.

## Consequences
- Whoever can change the Vercel project can change the page the phone runs.
- With the site or the internet down, a phone cannot connect through it. The Mac's own page still works.
- A network that keeps its devices apart, or a VPN on the phone, blocks it, as it blocks the local page.
- Chrome has said it wants WebRTC under its local network permission. That would be one "allow" question.
- The Mac app uses WebKit's own WebRTC, in a web view that is never shown (`mac/Sources/Quiet/PhoneLink.swift`), so
  it carries no WebRTC library. Tried on GitHub's virtual Mac, sandboxed, with a browser as the phone
  ([run](https://github.com/lurifaxel/soundgen/actions/runs/53032934606)); not yet with a real phone.
- `Quiet.command` still uses the local page.
