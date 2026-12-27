# Experiment: bed mode after turning over, and after the safety stop (simulated)

## Status
- `done`. Made-up desk only, nothing was played. 2026-12-27, about 09:37 to 09:55 UTC.

## Purpose
Two things spoiled [the first rehearsed night](2026-12-27_09-33_bed_mode_night_rehearsed.md): turning over lost
the quiet, and a hum twice as loud ended it.

## Turning over: can the app tell?
No. What the MacBook's microphone hears of the noise and the speakers hardly depends on where the head is: 0.04 to
5% for shifts of 5 to 20 cm ([bedside simulation](2026-12-26_23-07_bed_mode_simulated.md)). Trying each saved
setting does not help either, as the anti-tone at the ear is what would differ and the Mac does not hear it there.
So one key (S) switches sides. Each side is measured once and kept (`bed-left.json`, `bed-right.json`). Switching
to a measured side replays the short quiet speaker test and needs no phone.

## The safety stop
`--try-again`: on the stop, silent for 120 s (then 240, 480), then ear mode starts anew on the measured ear, fading
in from half. After the third it stays off. The guard and the speaker limit are unchanged. **Off unless asked
for**, as it changes what a safety stop does.

## Method
`python -m noise_cancelling.simulate_night`, now ten minutes: the head turns away at 220 s and back at 285 s, and
the hum doubles from 310 to 330 s.

## Results, simulated
| Stretch | dB quieter | Loudest anti-tones against the hum (dB) |
| --- | --- | --- |
| Turned over, on the old side's aim | 0.0 | -3.7 |
| Hum twice as loud (stopped) | 0.2 | -3.1 |
| A minute later (waiting) | 0.0 | silent |
| At the end, after starting again | 17.7 | +0.3 |

The switch itself is tested on the fake desk (`tests/test_bed_mode.py`): left, turned over, right measured, back.

## Correction
The rehearsal applied its head moves to the hum one on top of the other. Fixed. The earlier note's "turned over"
figure (0.6 dB) is 0.0 with this; its conclusions stand.

## Limits
No real room. A stop for another reason (volume, lid) would repeat after each wait, and end after the third.

## Decision
`keep`. Whether to start again after a safety stop is for the person.

Chosen by axel on 2026-12-27: start again, up to three times. It is now on by default (`--no-try-again` turns it off).

## Next Step
A real night try with `Bed.command`.
