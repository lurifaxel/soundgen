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
| 100 Hz | 15.1 dB | 5.4 dB | 0% |
| 150 Hz | 15.2 dB | 7.1 dB | 0% |
| 200 Hz | 15.3 dB | 8.1 dB | 0% |
| 300 Hz | 12.6 dB | 5.3 dB | 0% |
| 500 Hz | 9.8 dB | 3.8 dB | 0% |

Median dB with one condition changed:

| Change | 100 Hz | 200 Hz | 500 Hz |
| --- | --- | --- | --- |
| Phone held exactly at the ear | 15.9 | 17.1 | 12.8 |
| Phone held 5 cm off | 12.8 | 12.6 | 6.7 |
| Head does not move | 13.2 | 15.6 | 11.3 |
| Head moves 5 cm | 12.5 | 13.3 | 6.6 |
| Head moves 10 cm | 10.5 | 9.4 | 2.2 |
| 5% noise per reading | 9.9 | 7.8 | 6.0 |
| Noise strays 10 mHz per second | 10.5 | 11.5 | 8.6 |
| Test tones 0.3 times the noise | 11.5 | 9.4 | 7.7 |
| Noise 10 dB louder (`--headroom-db 5`), test tones limited to match | 3.5 | 8.8 | 4.5 |
| Another seed | 12.8 | 15.4 | 10.0 |

A whole hum (100 Hz with four harmonics, at the levels of `make_hum_wav.py`), all tones calibrated
together, `--hum`:

| Condition | Median | Worst tenth |
| --- | --- | --- |
| As above | 10.7 dB | 4.6 dB |
| Head moves 5 cm | 9.1 dB | 3.9 dB |
| Noise 10 dB louder | 5.0 dB | 3.1 dB |

## A fault the hum exposed
The first version measured the noise's frequency from one silent window before and one after the
test tones. A tone found more than 0.08 Hz off its true frequency then lost a whole turn: the hum's
500 Hz harmonic, 0.1 Hz off, gained 0.7 dB instead of 9. Two silent windows side by side now give
a rough rate first, which allows about 0.25 Hz.

## Delay between the paired readings
On hardware, the Mac reading paired with a phone reading is taken a little later, by the time the
phone's report takes to arrive. The session therefore moves to the noise's own frequency after the
first step, so that the tone stands still against the Mac. Hum, median:

| Delay | Keeping the first frequency | Moving to the noise's |
| --- | --- | --- |
| 0.3 s | 10.2 dB | 10.7 dB |
| 1 s | 7.8 dB | 10.4 dB |

`--lag-sec` sets the delay and `--no-retune` keeps the first frequency. The figures above use a
0.3 s delay with retuning.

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
