# Experiment: the both-ears scripts after the phone gain, pitch jump and distortion fixes

## Status
- `done`, in simulation only. Code: main at cb3b053 (PRs 40 to 43).
- Date: 2026-12-23.

## Purpose
Repeat [the earlier check](2026-12-23_11-15_runaway_fix_check.md) now that its open faults have
been worked on.

## Method
The same rehearsal room and faults, 6 rooms per case, both `run_ears.py` and `first_run.py`, with
pitch jumps and a silent Mac microphone added. The sizes of the faults are assumptions. The
harness was not kept. "Louder" is the level at both ears with the anti-tones on against off, in
the worst 2 seconds.

## Results

| Case | Worst seen, louder than doing nothing |
| --- | --- |
| No fault, and most others | up to 3.5 dB, while the distortion test plays uncorrected anti-tones |
| Speaker paths changed by 30% | 7 dB |
| Slow phone gain control (5 s, 70% of a change undone) | 9 dB |
| Fast phone gain control | 5 dB; often refused before cancelling |
| Speaker distortion, 10 or 30% | 2 dB; usually refused |
| Delay of 400 ms, pitch jumps of 0.3 to 3 Hz, silent Mac microphone | 4 dB or less |

Refusals also happen with a Mac microphone that adjusts its gain and with microphone and speaker
clocks 10 ppm apart. Nothing is cancelled then, which is safe.

## Decision
- `promote`: both scripts may be tried on hardware with a quiet noise.

## Conclusion
No case tried runs away. Both scripts ask the phone for `voice_recognition`, which should keep its
gain control off; that is not measured on the phone used here. Several faults leave the cancelling
safe but close to useless.

## Next Step
On hardware: does the distortion test pass, and does the phone's level hold steady during the
ear holds?
