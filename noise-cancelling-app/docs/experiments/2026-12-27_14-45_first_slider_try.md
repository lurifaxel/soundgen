# Experiment: first real try of the slider, without the phone

## Status
- `done`. 2026-12-27, the app open 14:44:11 to about 14:48 UTC, tone stopped 14:48.
  About 2.5 minutes from "No phone?" to the third answer.

## Purpose
[The slider](2026-12-27_13-30_slide_instead_of_answering.md) had only been simulated. Does it get quiet by ear, and
is it easy to stop at the quietest place?

## Hypothesis
Three slides take about 45 seconds and leave the tone clearly quieter.

## Control / Variable
The same tone throughout. The listener moves the slider; the app moves timing, level, then timing again.

## Primary Metric
What the listener says. No microphone was at the ears.

## Setup
- A 150 Hz tone from the other Mac (`scripts/noise_player.py --remote`, volume 60).
- Main Mac speakers, volume 70. No phone, no extra speaker.
- Commit 8e26e92.

## Run Command
`python scripts/quiet.py --first-time`, then "No phone? Do it by ear". Run by the listener.

## Artifacts
`runs/user/20261227-144411-973957/report.json`, `runs/user/by_ear.json` (main checkout, not in git).

## Results
The listener: "It got quite good. But it took quite a while. And it seemed like it was obvious that one half always
seemed better than the other, but I wasn't sure so I wanted to look through all of it."

Settings are against the one that would cancel at the Mac's own microphone:

| Slide | Answered after | Level | Timing |
| --- | --- | --- | --- |
| 1 | 58 s (includes the listening and test sounds) | +6.0 dB | +43 degrees |
| 2 | 47 s more | +5.0 dB | +43 degrees |
| 3 | 55 s more | +5.0 dB | +46 degrees |

- The three answers agree within 1 dB and 3 degrees, so the second and third slide changed little.
- About 3 times the simulated 45 seconds. The made-up listener took 10 s a slide.
- All three done, then off and on once. No stalls, errors or safety stops.
- By the measured speaker paths the Mac's microphone should hear the tone about 2 dB louder at the end. That is
  expected when the quiet place is at the ears, and was not read with a microphone.

## Limits
How much quieter it got at either ear is not known. The app saves where each slide ended, not the slider's
movements or how loud the tone was at the Mac.

## Decision
`tune`: it works by ear, and it is too slow.

## Conclusion
The answers repeat well. The time goes to looking through the half of the slider that is plainly worse.

## Next Step
Find out whether the app can tell beforehand which part of the slider to show, so there is less to look through.
Fewer slides when the second lands where the first did would also save time.
