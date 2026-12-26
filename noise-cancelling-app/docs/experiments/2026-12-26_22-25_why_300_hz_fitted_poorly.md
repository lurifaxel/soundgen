# Why did 300 Hz fit 58% wrong in the buzz takes? (replayed, no sound)

## Status
- `done`. 2026-12-26. The two takes of run `20261226-221414-476053`, replayed; the recordings stay in `runs/`.

## Purpose
300 Hz had 58 and 59% unexplained at both ears, 150 and 450 Hz 3 to 4%.

## Method
`solve/raw_hold.py` read the phone's sound tone by tone in blocks of three periods of that tone. Replayed with every
tone read in 20 ms blocks and fitted together.

## Results
| Ear | 300 Hz before | 300 Hz after | 150 / 450 Hz after |
| --- | --- | --- | --- |
| left | 58% | 2.9% | 3.7 / 1.2% |
| right | 59% | 3.1% | 3.9 / 1.5% |

## Conclusion
The reading, not the sound: at 300 Hz the block was 10 ms, one and a half periods of the 150 Hz tone, which is
several times louder and counted into it. 450 Hz got one whole period, so it was spared. The turns, the speakers'
harmonic and the buzz changing are not needed to explain it. The fitted paths moved only a few percent, so this was
mostly a false alarm and **does not explain why 300 Hz was weakest at `c`**.

In the `c` check of the same run the follower fell silent on 300 Hz alone for about 2.5 s of the first round
(phone 300 Hz back at its level in silence, then restarted at half), which by itself holds that tone's average near
8 dB; the other readings were 12 to 22 dB. Which of its rules fired is not logged. A guess: the MacBook hears the
300 Hz anti-tone five times louder than the noise, so a small misreading of the speakers looks like a changed noise.

## Changed
- Every tone of a take is fitted together (`demodulate_all`).
- `simulate_reference` uses the measured speaker map (`speaker_map_mac.json`) instead of a guessed roll-off.

## Next Step
Log why a follower falls silent, then replay or repeat `c` and see which rule it is at 300 Hz.
