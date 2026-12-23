# Experiment: calibrate at each ear, then cancel without the phone, simulated

## Status
- `done`
- Date: 2026-12-23. Simulation only, no hardware.

## Purpose
[Measuring the noise at each ear](2026-12-23_05-13_simulated_ear_estimates.md) gave 17 dB, but
assumed the measurements. Simulate making them one after another, with the code a session would use.

## Hypothesis
With the steps a user would take, both ears get within 3 dB of 17 dB quieter at 200 Hz in the
median room.

## Control
Scene of [the first ear simulation](2026-12-23_05-05_simulated_ears.md). The MacBook microphone is
beside the left speaker. The phone is held 2 cm off each ear, the head then moves 2 cm, each
reading carries 1% noise, the noise's frequency strays by 1 mHz per second, and the phone clock
differs from the Mac's by 10 parts per million. Test tones are as loud as the noise at the head.

## Variable
One condition at a time, listed in the second table.

## Primary Metric
Reduction summed over both true ears, median of 100 rooms and noise positions, from 30 to 60 s
after the phone is put away.

## Run Command
```bash
python -m noise_cancelling.simulate_calibration
```

Takes about 1 minute.

## Results
| Around | Median | Worst tenth | Made louder |
| --- | --- | --- | --- |
| 100 Hz | 11.6 dB | 2.6 dB | 0% |
| 150 Hz | 15.6 dB | 7.7 dB | 0% |
| 200 Hz | 15.1 dB | 7.2 dB | 0% |
| 300 Hz | 12.7 dB | 6.0 dB | 1% |
| 500 Hz | 9.9 dB | 3.5 dB | 1% |

Median dB with one condition changed:

| Change | 100 Hz | 200 Hz | 500 Hz |
| --- | --- | --- | --- |
| Phone held exactly at the ear | 12.0 | 16.5 | 11.4 |
| Phone held 5 cm off | 10.3 | 12.0 | 7.1 |
| Head does not move | 12.3 | 15.6 | 10.3 |
| Head moves 5 cm | 10.5 | 12.3 | 7.2 |
| Head moves 10 cm | 8.9 | 9.0 | 2.9 |
| 5% noise per reading | 8.7 | 7.8 | 6.4 |
| Noise strays 10 mHz per second | 10.0 | 13.0 | 8.7 |
| Test tones 0.3 times the noise | 10.0 | 9.9 | 7.7 |
| Noise 10 dB louder (`--headroom-db 5`), test tones limited to match | 3.1 | 8.5 | 4.3 |
| Another seed | 12.4 | 15.1 | 9.3 |

A whole hum (100 Hz with four harmonics, as `make_hum_wav.py` makes it), all tones calibrated
together, `--hum`:

| Condition | Median | Worst tenth |
| --- | --- | --- |
| As above | 9.3 dB | 4.8 dB |
| Head moves 5 cm | 8.0 dB | 4.3 dB |
| Noise 10 dB louder | 4.1 dB | 2.5 dB |

The hum gains less than its strongest tones would suggest, because the 100 Hz fundamental and
the upper harmonics, the weaker spots in the first table, both count.

## Decision
- `promote`

## Conclusion
The hypothesis holds: 15 dB at 200 Hz, and the phone is not needed afterwards. What matters most
is a clean reading (noise per reading, loud enough test tones) and keeping the head within about
5 cm of where it was. At 100 Hz with a loud noise the speakers are the limit.

## Next Step
Record the MacBook microphone and wire these steps into a session. With hardware, first check how
much noise one reading really carries, and how steady the path to the MacBook microphone is.

## Notes
- Speakers are exact and linear, there is no self-noise in them, and the windows of the phone and
  the Mac are assigned to the right test tone without error.
- One noise source. Each tone of the hum is simulated on its own, so test tones do not disturb
  each other. A user's hand and the phone near the head are not modelled.
- Other simplifications are in [ADR 0006](../adrs/0006-simulate-the-ears.md).
