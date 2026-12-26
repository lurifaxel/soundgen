# Experiment: the three-tone buzz in the one-button app, twice

## Status
- `done`. 2026-12-26. Written afterwards from the saved logs.

## Purpose
axel listens to the buzz (150, 300, 450 Hz) being cancelled at their own ears.

## Method
`Quiet.command`, Mac volume 70, `buzz-150Hz.wav` from the other MacBook at volume 26. Runs
`runs/user/20261226-223238-532184` (main 939ff34) and `-223945-189852` (main e25c5ae). The phone's takes are saved.

## Results
dB quieter, built-in check, at 150 / 300 / 450 Hz.

| Run | Start | Left | Right | Misfit, worst tone (L, R) | Quiet after |
| --- | --- | --- | --- | --- | --- |
| 223238 | measured | 20 / 28 / 8 | 19 / 11 / 0.0 | 0.42, 0.09 (retried from 0.35) | 45 s |
| 223945 | saved | | | | 20 s |
| 223945, measured again | | 20 / 25 / 20 | 22 / 21 / 11 | 0.07, 0.06 | |

- 223238 refused the single tone's calibration (another pitch) and **left 450 Hz out**.
- 223945 reused the buzz calibration without the phone (apart 0.025), then all three tones were cancelled.
- No anti-tone dropped out in 29 and 28 readings, no stalls; speakers below their limit.
- Camera: the head moved 9 to 26 mm between takes; phone 1 to 3 cm within a take.
- axel, after 223238: "Much better. Not sure if I could hear the anti-tones at all. It felt like about half of the buzz
  dropped off (or rather came back when I turned anti-tones off)."
- axel, after 223945: "I'm impressed, that's better".

## Limits
Built-in readings, no `c` check. One reading every 1 to 2 s, so a shorter dropout would be missed.

## Decision
`keep`

## Comparing the takes (added 23:15 UTC)
- **Both runs measured with the same code** (`live_ears_raw.py`, `raw_hold.py` unchanged from 939ff34 to e25c5ae),
  so the better reduction is not from new measuring code.
- 223238, left ear: 42% unexplained at 300 and 450 Hz was short bursts of other noise. Leaving out the blocks with
  twice the usual sound besides the tones gives 5% and 4%. The same code leaves older clean takes unchanged.
- 223238, right ear, 450 Hz: the retry's reading fitted well (2%) and agreed with the first one, yet the check
  read 0 dB. Why is **not known**; the check's readings were not saved. They are now (`tone check` in the log), and
  a tone that fails is read twice.

## Head and phone movement (simulated, made-up rooms)
Throwaway scripts, 80-120 rooms; one ear aimed within a take, both between the ears.

| 450 Hz, left ear median | 0 | 1 cm | 2.6 cm | 5 cm |
| --- | --- | --- | --- | --- |
| Head moved between the two ears, left ear | 14.0 dB | 12.3 | 9.9 | 8.1 |
| Same, speaker paths corrected by camera | 13.8 dB | 12.1 | 9.9 | 7.7 |

- **Correcting by camera gains nothing** here either: the noise's path changes too.
- Phone moving within a take, scored at its middle position: jumping 1 cm halfway costs about 3 dB against still,
  3 cm about 11 dB, a steady drift of 3 cm about 3 dB. These are from an idealised 36 dB, and the misfit does not
  show it (2-5%).
- **Limit for the window:** phone still within 1 cm while it records, and within 2 cm of the ear.

## Next Step
One listen with the burst removal and the check read twice; read `tone check` if a tone is left out.

