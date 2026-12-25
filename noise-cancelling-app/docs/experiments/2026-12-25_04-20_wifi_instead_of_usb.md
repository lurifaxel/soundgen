# Experiment: Wi-Fi instead of the USB cable (simulated, and the web page in a headless browser)

## Status
- `done`
- Start time: 2026-12-25:04-20-00
- End time:   2026-12-25:04-32-27
- The practice-desk runs took about 10 min and 3 min, the full test suite 4 min.

## Purpose
Whether the phone can be connected without a cable, what that costs in dB, and whether a web page can stand in
for the phone app.

## How the code uses the phone's sound
- The phone works out each tone's level and angle itself, on its own sample count, and sends those numbers
  (`/api/tone-bank`). A late or lost message does not change them.
- Cancelling does not use the phone at all. The ear holds and the quick hold use angle and level; the check
  after uses only levels.
- What a delay does touch: the Mac reads its own microphone when the phone's reading arrives, so the two
  windows drift apart by the delay, and a wandering hum turns in between. A delay near a second or more can
  also let a reading from before the latest test tone pass as new (`ear_rig.Rig.phone_tones`).
- So there is no need to stream raw sound, which was the first idea.

## Hypothesis
Ordinary Wi-Fi delays cost less than 1 dB at the ears.

## Control and variable
The same made-up desks (scenarios baseline, speakers-as-tonight, quick; seeds 1 to 8). The link varies:

| Link | Delay each way | Plus, on average | Stalls | Readings lost |
| --- | --- | --- | --- | --- |
| usb | none | none | none | none |
| wifi | 20 ms | 30 ms | 5% up to 0.3 s | 2% |
| bad-wifi | 100 ms | 100 ms | 10% up to 1 s | 10% |
| awful | 500 ms | 300 ms | 20% up to 2 s | 20% |

These are guesses, not measurements of axel's network. Also varied: the hum's pitch wander (0.01 and 0.05 Hz)
and the phone's clock drift (as measured, and five times it).

## Primary metric
True reduction at the ears, against USB on the same desk (median over both ears, and the worst).

## Run command
```bash
python scripts/practice_wifi.py --wander 0.01 0.05
python scripts/practice_wifi.py --links usb wifi --clock 5
```

## Results (simulated)

| Wander | Clock | Link | Finished | Ears dB | Against USB | Worst | Run s |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 0.01 | 1 | usb | 24/24 | 10.6 | 0.0 | 0.0 | 176 |
| 0.01 | 1 | wifi | 24/24 | 10.7 | 0.0 | -0.5 | 177 |
| 0.01 | 1 | bad-wifi | 24/24 | 10.5 | -0.1 | -1.2 | 180 |
| 0.01 | 1 | awful | 24/24 | 7.1 | -0.6 | -9.4 | 218 |
| 0.05 | 1 | usb | 24/24 | 5.1 | 0.0 | 0.0 | 176 |
| 0.05 | 1 | wifi | 24/24 | 5.1 | 0.0 | -1.7 | 177 |
| 0.05 | 1 | bad-wifi | 24/24 | 5.0 | -0.1 | -2.4 | 181 |
| 0.05 | 1 | awful | 24/24 | 5.0 | -0.8 | -8.0 | 218 |
| 0.01 | 5 | usb | 24/24 | 10.6 | 0.0 | 0.0 | 176 |
| 0.01 | 5 | wifi | 24/24 | 10.7 | 0.0 | -0.5 | 177 |

"Finished" counts runs with a result at both ears. One run of the 0.05 awful quick ones ended because an ear
got louder.

## The web page (no sound played)
In headless Chromium with a made-up microphone playing 100 Hz, over HTTPS on the container's own address:
20 readings over 10.6 s agreed in angle to under 0.000001 rad, a 3 s raw recording arrived at the right
level, and the browser reported echo cancellation, noise suppression, gain control and voice isolation off.
Requests without the key were refused. Not tried: a real phone, the certificate warning on iPhone or
Android, or a run of `first_run.py` against the page.

Found on the way: the server's event stream sent multi-line JSON without a `data:` on each line, so no
browser could read it. It is one line now. React Native has no `EventSource`, so the Android app has likely
been polling once a second.

## What browsers allow
- A page gets the microphone only over HTTPS or on the device itself, hence the Mac's own certificate.
- WebKit supports turning echo cancellation off, and its developer wrote that this also turns off gain
  control ([bug 179411](https://bugs.webkit.org/show_bug.cgi?id=179411), 2019). Whether an iPhone leaves the
  sound otherwise untouched is not shown anywhere I found.
- On Android, what Chrome or the phone's maker still does to the sound can only be seen on the phone. The
  app's `voice_recognition` source cannot be chosen from a page.

## Decision
`promote`: offer the web page beside USB. USB stays the default.

## Conclusion
In simulation the link hardly matters up to delays of a few tenths of a second. The open risk is the phone
browser's microphone processing, not timing.

## Next step
On the real phone: open the page and read its "Sound processing" line (silent), then compare one run over USB
with one over the page (with sound). Steps in [the runbook](../runbook.md#without-the-cable).

## Notes
- The Android app can also go over Wi-Fi unchanged: type `http://<the Mac's address>:8765` into it.
  That plain server has no key, so anyone on the network can reach it; it already listens on all
  interfaces during a USB run.
- If real Wi-Fi turns out to be awful: wait for a reading whose window starts after the command reached the
  phone, instead of after the first reading seen.
