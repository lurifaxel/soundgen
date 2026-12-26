# Experiment: the 2 s calibration on the real Macs

## Status
- `done`. 2026-12-26, the phone propped in one spot.

## Purpose
First real-sound check of measuring each ear in about 1.9 s (PR 210).

## Method
`live_cancel.py --ears --unattended 30 --volume 55`, then with `--pause 3`, then the first again. 150 Hz from the other
MacBook at volume 60. The one spot stands for both ears; checks are of the left.

## Results

| Run (`runs/live-ears/`) | Options | Left ear, dB quieter: 10 s, 30 s, aimed again |
| --- | --- | --- |
| `20261226-200824-924700` | | 10.2, cut short, cut short |
| `20261226-201133-793165` | `--pause 3` | 18.2, 19.5, 11.7 |
| `20261226-201410-108299` | | **-3.2, -3.8, -2.5** (louder) |

- In the third run the hold got the noise at the left ear wrong (0.039 against 0.109 and 0.108 in the other two). The
  later re-hold found about -2.3 times that and was rejected as implausible. No "unsteady" warning had fired.
- In the first run a barely present tone at 300 Hz was taken up: the right ear was called unsteady three times, and
  both later checks said the noise had stopped.
- No stalls.

## Limits
One run of each, one spot, one pitch. Nothing here shows that the pause matters.

## Decision
`tune`. A short hold can be badly wrong without saying so.

## Next Step
Require the two halves of a short hold to agree, and leave out very faint extra tones. Then repeat several times.
