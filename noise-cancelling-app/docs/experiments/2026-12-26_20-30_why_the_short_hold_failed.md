# Experiment: why a short hold made the ear louder, from the raw sound of three real runs

## Status
- `done`. 2026-12-26, offline, from the phone recordings behind `runs/live-ears/` 20:08, 20:11 and 20:14 UTC.

## Method
The recordings solved again with `solve/raw_hold.py`, and with one more condition: the noise found must have the
size the phone heard with the speakers silent (1.24e-4).

## Results
| Left ear hold | noise found | speakers against noise, left / right |
| --- | --- | --- |
| C, as run | 0.45e-4 | 31.6 / 30.4 |
| C, with the level | 1.23e-4 | 13.4 / 11.6 |
| B | 1.24e-4 | 13.1 / 11.6 |
| A | 1.24e-4 | 12.7 / 11.1 |

In C both speakers' test turns cancelled the noise to about a third and sounded alike, so two playing turns were
taken for the two silent ones, half a round out. Not the phone's timing, and not the bump (which came later).
With the level as a condition C agrees with A and B.

## Changes
- The turns are now silent three times, left, right: no shift can swap playing and silent ones.
- A reading must agree with the noise's level, its two parts with each other, and the next best delay must fit
  clearly worse, or it is taken again, longer.
- Each ear is tried with the anti-tone on and off before it is accepted; under 3 dB it is refused.
- A tone 20 dB under the loudest is left out. `a` takes a third reading when the second differs a lot from the
  first, and believes two that agree.

## Limits
The new turns have not been played on the Macs. The old recordings cannot test them.

## Decision
`tune`.

## Next Step
Repeat the propped runs on the real Macs: `live_cancel.py --ears --unattended 30 --volume 55`.
