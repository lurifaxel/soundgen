# Experiment: work out the ears' sound from other microphones, simulated

## Status
- `done`
- Date: 2026-12-23. Simulation only, no hardware.

## Purpose
The canceller silences the phone, not the ears. Find a way to aim at the ears with the
microphones a user has: the phone and the MacBook.

## Hypothesis
If the noise at the ears is estimated from fixed microphones, both ears get at least 10 dB
quieter at 200 Hz in the median case.

## Control
The scene of [the first ear simulation](2026-12-23_05-05_simulated_ears.md). Separate left and right
signals. Everything measured beforehand is off by about 5%, and the head has moved 2 cm since.

## Variable
How the noise at the ears is estimated:

- **Phone only:** no estimate. Today's canceller.
- **Geometry:** from positions alone, as if noise came from everywhere and nothing echoed.
- **Other noises:** the ears were measured earlier in this room, with 30 noises in other places.
- **This noise:** the ears were measured earlier with this very noise, which has not moved.

## Primary Metric
Reduction summed over both ears, median of 240 cases (40 rooms, 6 noises each).

## Run Command
```bash
python -m noise_cancelling.simulate_estimates --rooms 40 --frequencies 200
```

One frequency takes about 30 s. The rows below add `--phone head`, `--moved-cm`, `--error` or `--signals 1`.

## Results
Median (worst tenth) in dB, phone on the desk beside the MacBook:

| Around | Phone only | Geometry | Other noises, phone | Other noises, phone and Mac | This noise |
| --- | --- | --- | --- | --- | --- |
| 100 Hz | 1.3 (-4.1) | 1.2 (-5.0) | 2.2 (-4.1) | 4.3 (-1.9) | **12.4** (4.1) |
| 150 Hz | 0.5 (-3.4) | 0.9 (-2.5) | 1.4 (-3.4) | 4.0 (-2.6) | **17.5** (8.7) |
| 200 Hz | -0.7 (-7.1) | 0.4 (-3.3) | 0.7 (-2.5) | 1.9 (-3.7) | **16.7** (9.7) |
| 300 Hz | -1.3 (-7.5) | 0.1 (-0.9) | 0.1 (-2.0) | 0.1 (-2.5) | **15.6** (6.0) |
| 500 Hz | -2.2 (-7.4) | 0.0 (-1.4) | 0.0 (-1.6) | -0.1 (-2.3) | **12.5** (5.8) |

Phone 11 cm from one ear instead of on the desk:

| Around | Phone only | Other noises, phone and Mac | This noise |
| --- | --- | --- | --- |
| 100 Hz | 5.8 (0.9) | 7.0 (1.9) | 12.4 (4.1) |
| 150 Hz | 9.2 (1.9) | 10.4 (3.6) | 17.5 (8.7) |
| 200 Hz | 4.8 (-2.3) | 6.5 (-0.2) | 16.7 (9.7) |
| 300 Hz | 1.5 (-3.6) | 3.2 (-2.1) | 15.6 (5.8) |
| 500 Hz | -0.8 (-4.4) | 1.9 (-1.7) | 12.4 (5.6) |

What "this noise" stands up to, median dB (120 cases per row):

| Change | 150 Hz | 200 Hz | 300 Hz | 500 Hz |
| --- | --- | --- | --- | --- |
| Head moved 5 cm since | 16.6 | 12.9 | 12.1 | 6.2 |
| Head moved 10 cm since | 13.6 | 9.9 | 8.3 | 2.8 |
| Measurements off by 20%, not 5% | 9.1 | 8.3 | 7.5 | 7.4 |
| Same signal on both speakers | 14.8 | 9.8 | 7.5 | 3.3 |
| Another seed | 17.0 | 15.6 | 15.4 | 12.7 |

## Decision
- `promote` measuring this noise at the ears
- `discard` estimating the ears without having measured this noise there

## Conclusion
The hypothesis holds for one method only. A steady noise that stays put, such as a fan, has a fixed
relation between the ears and any fixed microphone. Hold the phone at each ear once, and the desk
phone is enough afterwards. Everything that avoids that step gives about 0 to 4 dB with the phone
on the desk, even with 30 example noises or the Mac's microphone added.

Without a measurement at the ears, moving the phone next to the head is the better choice, but it
does little from 300 Hz up.

## Next Step
Simulate the measuring itself with the real controller: noise, left speaker and right speaker, at
each ear and then at the desk, one after the other. The risk is accuracy. 5% is about 3 degrees and
0.4 dB, while `--mode reuse` on the rig was up to about 60 degrees and 2 times off
([note](2026-12-22_20-30_reuse_speaker_path.md)).

## Notes
- Moving the noise, or a second source of the same tone, breaks the relation. Neither was simulated.
- The speakers were measured at the ears too, for "other noises" and "this noise".
- Other simplifications are in [ADR 0006](../adrs/0006-simulate-the-ears.md).
