# Can the sandboxed Mac app be reached by the hosted phone page with no WebRTC library?

No phone and no sound. Written afterwards, from the runs of `mac/phone_check.sh` on GitHub's Mac.

## Setup

The app (`Quiet --link-check`) holds WebKit's WebRTC in a web view that is never shown. The hosted page is served on
the same Mac (`tests/hosted_site.mjs`), and Chromium with a made-up microphone plays the phone. Pass: more than 8 kB
of sound, a heartbeat, and a reading of the tone that the app asked for.

## Result

| Run | Outcome |
| --- | --- |
| [53032263283](https://github.com/lurifaxel/soundgen/actions/runs/53032263283) | FAIL: linked, 40 kB of sound and a heartbeat, no tone reading |
| [53032934606](https://github.com/lurifaxel/soundgen/actions/runs/53032934606) | PASS: 161 kB of sound, heartbeat, tone reading |

The first failure had two causes, fixed together: the command was sent before the web view's script ran and so was
lost, and a web view that is not shown may be put to sleep, which macOS 14 and later can be told not to do.

## What it means

The app needs no third-party library for the phone. Not shown: a real phone over Wi-Fi, the question macOS may ask
about the local network, and whether the link holds for minutes.
