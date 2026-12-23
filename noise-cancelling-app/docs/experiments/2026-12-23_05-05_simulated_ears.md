# Experiment: what the ears hear, simulated

## Status
- `done`
- Date: 2026-12-23. Simulation only, no hardware.

## Purpose
Find out what a listener's ears gain when the phone goes quiet, and what better aim could give.

## Hypothesis
If the anti-noise is aimed at the phone, the ears gain little above 200 Hz, because the phone is
too many centimetres away from them.

## Control
MacBook speakers 26 cm apart and 55 cm in front of the head, 30 cm below it. Phone beside the
MacBook. Echoes fade by 60 dB in 0.4 s. The Mac can play 15 dB louder than the noise above 130 Hz.

## Variable
What the anti-noise is aimed at: the phone, both ears with one signal, both ears with two.

## Primary Metric
Reduction summed over both ears, median of 100 cases.

## Run Command
```bash
python -m noise_cancelling.simulate_ears
```

Takes about 40 s. Other rows below add `--head-error-cm`, `--headroom-db`, `--echo-time-sec` or `--seed`.

## Results
Median (worst tenth) in dB, and for the phone the share of cases where the ears got *louder*.
The two right-hand columns assume a head position 2 cm off, with everything else known.

| Around | Aimed at the phone | One signal, both ears | Two signals, both ears |
| --- | --- | --- | --- |
| 80 Hz | 1.6 (-2.4), louder in 25% | 6.5 (1.3) | 6.6 (1.3) |
| 100 Hz | 2.7 (-2.9), louder in 23% | 9.2 (3.3) | 10.4 (3.7) |
| 150 Hz | 0.4 (-4.1), louder in 44% | 11.7 (5.4) | 20.8 (9.1) |
| 200 Hz | -0.4 (-5.0), louder in 56% | 10.4 (3.2) | 20.1 (9.2) |
| 300 Hz | -1.0 (-6.7), louder in 65% | 6.7 (1.1) | 15.1 (6.0) |
| 500 Hz | -1.1 (-7.1), louder in 63% | 3.3 (0.5) | 13.5 (5.8) |

Changing one thing at a time:

- **Noise 10 dB louder** (`--headroom-db 5`): the speakers become the limit. Two signals fall to 7.9 dB
  at 200 Hz and 2.5 dB at 100 Hz, hardly better than one.
- **No echoes** (`--echo-time-sec 0`): aiming at the phone gives 6.2 dB at 100 Hz and 2.7 dB at 200 Hz.
  Echoes make the phone a worse stand-in for the ears.
- **Head position further off**: see [ear tracking](../paths/ear-tracking.md).
- **Another seed** (`--seed 2`): medians moved by up to 1.4 dB for the phone, 3.5 dB for one signal
  and 6.6 dB for two signals. The largest shifts were at 100 Hz. The order of the columns held,
  except at 80 Hz, where one and two signals are level.

Counting twice as many echoes changed the phone and one-signal medians by 0.2 dB at 100, 200 and
400 Hz. Two-signal medians with an exact head position are not stable, so none are given here.

## Decision
- `promote`

## Conclusion
The hypothesis holds, and at low frequency too: a quiet phone says little about the ears. Aiming
at the ears is worth far more than any gain at the phone. Up to about 100 Hz
two signals add little; from 150 Hz they are clearly better, if the noise leaves the speakers room to play.

## Next Step
Simulate working out the ears' sound from microphones that are not at the ears. See
[cancelling at both ears](../paths/both-ears.md). With hardware: hold the phone at each ear in turn
while the anti-noise holds.

## Notes
The model's simplifications are listed in [ADR 0006](../adrs/0006-simulate-the-ears.md).
