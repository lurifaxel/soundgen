# A user mode beside the developer tools

## Status
Accepted, 2026-12-26. A hosted page was built too: [ADR 0010](0010-hosted-phone-page.md).

## Context
axel wants a mode in the live app that does exactly what a user would get, with the least hassle. The terminal
commands need a second command for the phone, key presses and options.

## Decision
`Quiet.command` (or `scripts/quiet.py`) opens one window (`noise_cancelling/user_mode/`). It starts the phone's
server itself and runs ear mode (`live_ears.py`) unchanged underneath, turning its lines into one screen at a time.

- The phone is asked for only when the ears must be measured. The saved measurement (`runs/user/ears.json`,
  apart from the developer's) is used as long as `live_ears_saved.py` allows: its check passing, up to a month.
- A failure ends the run with a plain reason and "Try again", instead of waiting for a key.
- What the user had to do, and how long until quiet, is kept in `runs/user/<time>/report.json`.

## The phone's certificate warning
The page needs HTTPS for the microphone, and the Mac signs its own certificate, so the phone warns once per
address. Ways out, none needed for the first version:

| Way | Needs | Cost |
| --- | --- | --- |
| A public certificate for a name that points at the Mac's local address, as Plex does | a domain, a small service that issues one certificate per install | some routers refuse public names that point to local addresses |
| A public page that reaches the Mac over WebRTC | a hosted page and a small server to pair the two | the phone's sound path has to be rebuilt |
| A phone app | a store release | something to install |

The first is the one to build when the warning matters: the page and server stay as they are.
