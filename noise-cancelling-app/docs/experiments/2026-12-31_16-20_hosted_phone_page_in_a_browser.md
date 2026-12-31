# Experiment: hosted phone page, end to end in a browser

## Status
`done`, 2026-12-31. No phone, Mac or sound: a Linux container. Written after the runs.

## Purpose
Does the page served as Vercel would serve it connect straight to the Mac's server, and what does it add in delay
against the Mac's own page?

## Setup
Chromium with a made-up microphone (440 Hz and a little noise); `api/pair.js` run by node, its cache in memory;
`aiortc` 1.18. All on one machine.

## Run Command
`python tests/hosted_browser.py`

## Results
Connected; heartbeat, sound, tone readings and a 2 s raw recording arrived; a command reached the page; a reload
connected again.

One 20 ms block of sound, from the page asking to send it until the server has it, 500 blocks, three runs:

| Way | Median | 19 in 20 within | Worst |
| --- | --- | --- | --- |
| Hosted page (WebRTC) | 0.8 to 1.0 ms | 0.9 to 1.2 ms | 1.6 to 3.2 ms |
| Mac's own page (HTTPS) | 1.4 to 1.6 ms | 1.7 to 2.0 ms | 5.7 to 7.6 ms |

Deployed site (same day, about 16:22 UTC, `python tests/hosted_browser.py https://soundgen-phone.vercel.app`): all the
same checks passed. Blocks took 1.1 ms median (WebRTC) against 1.8 ms (own page) in one run.

Two function instances: a note was left at `api/pair`, a merge then deployed a new version (live after 19 s), and the
new deployment handed out the old note. So the pairing box is shared between instances, not held in one's memory.

## Conclusion
The hosted way adds no delay in processing: it was slightly faster than the local page.

Not shown: anything over Wi-Fi (lost packets are resent by both ways, but not alike), Safari on an iPhone, Chrome
on Android.

## Next Step
One sitting with the phone on the same Wi-Fi as a
Mac: scan, tap Start, and compare lost sound with the Mac's own page.
