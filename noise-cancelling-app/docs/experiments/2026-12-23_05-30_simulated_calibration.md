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

Takes about 2 minutes. Every change is tried on the same rooms and noises.

## Results
| Around | Median | Worst tenth | Made louder |
| --- | --- | --- | --- |
| 100 Hz | 13.3 dB | 3.7 dB | 0% |
| 150 Hz | 17.2 dB | 8.3 dB | 0% |
| 200 Hz | 14.5 dB | 6.2 dB | 1% |
| 300 Hz | 12.8 dB | 4.5 dB | 0% |
| 500 Hz | 10.6 dB | 4.8 dB | 0% |

Median dB with one condition changed:

| Change | 100 Hz | 200 Hz | 500 Hz |
| --- | --- | --- | --- |
| Phone held exactly at the ear | 13.9 | 16.7 | 12.7 |
| Phone held 5 cm off | 12.0 | 11.9 | 6.4 |
| Head does not move | 13.8 | 16.4 | 12.3 |
| Head moves 5 cm | 12.5 | 12.3 | 7.0 |
| Head moves 10 cm | 10.1 | 8.8 | 3.1 |
| 5% noise per reading | 9.7 | 8.8 | 7.1 |
| Noise strays 10 mHz per second | 11.8 | 12.7 | 9.6 |
| Test tones 0.3 times the noise | 11.9 | 11.1 | 8.4 |
| Noise 10 dB louder (`--headroom-db 5`), test tones limited to match | 3.1 | 8.4 | 4.8 |
| Another seed | 12.4 | 14.8 | 9.4 |

A whole hum (100 Hz with four harmonics, at the levels of `make_hum_wav.py`), all tones calibrated
together, `--hum`:

| Condition | Median | Worst tenth |
| --- | --- | --- |
| As above | 11.8 dB | 6.2 dB |
| Head moves 5 cm | 9.8 dB | 4.5 dB |
| Noise 10 dB louder | 5.1 dB | 3.2 dB |
| Each harmonic strays 10 mHz times its number per second | 7.2 dB | 3.4 dB |

## A noise that drifts in pitch
The first version followed such a hum badly: 0.9 dB in the last row's case. Two changes fixed it.

- The speakers are now learned from short test tones, each between two silent windows, so the
  noise under a test tone is read from just before and after it. On 40 rooms with a drifting
  200 Hz tone, the error in the speaker paths fell from 8% to 1.5% (median).
- The session corrects every 0.4 s instead of every 1.3 s. It only listens to the MacBook
  microphone there, so it need not wait for the phone.

## A fault the hum exposed
The first version measured the noise's frequency from one silent window before and one after the
test tones. A tone found more than 0.08 Hz off its true frequency then lost a whole turn: the hum's
500 Hz harmonic, 0.1 Hz off, gained 0.7 dB instead of 9 (figures from before the changes above). Two silent windows side by side now give
a rough rate first, which allows about 0.25 Hz.

## Telling a bad reading
Each speaker's test tone is played twice at each ear, so that the readings can disagree. What
they leave unexplained, as a share of what the test tones added, grows with the trouble
(200 Hz, worst of the two ears, 100 rooms):

| Condition | Median | Nine in ten under | Reduction, median |
| --- | --- | --- | --- |
| As above | 5% | 15% | 14.8 dB |
| 3% noise per reading | 15% | 42% | 12.4 dB |
| 5% noise per reading | 25% | 67% | 9.4 dB |
| 10% noise per reading | 45% | 104% | 5.2 dB |

The session offers to measure again above 30%. A bumped phone or a cough shows the same way.

## Delay between the paired readings
On hardware, the Mac reading paired with a phone reading is taken a little later, by the time the
phone's report takes to arrive. The session therefore moves to the noise's own frequency after the
first step, so that the tone stands still against the Mac. Hum, median:

| Delay | Keeping the first frequency | Moving to the noise's |
| --- | --- | --- |
| 0.3 s | 11.2 dB | 11.8 dB |
| 1 s | 8.5 dB | 10.8 dB |

`--lag-sec` sets the delay and `--no-retune` keeps the first frequency. The figures above use a
0.3 s delay with retuning.

## Which noises it cannot handle
The calibration learns how one source, where it stands, sounds at the ears. Median dB:

| After calibrating | 100 Hz | 200 Hz | 500 Hz |
| --- | --- | --- | --- |
| Source stays | 13.3 | 14.5 | 10.6 |
| Source moved 2 cm (`--noise-moved-cm 2`) | 12.9 | 13.3 | 8.9 |
| Source moved 10 cm | 10.2 | 8.2 | 2.2 |
| Source moved 50 cm | 5.5 | -0.6 | -1.4 |

A second source of the same tone, there during the calibration too (`--second-level`):

| Second source | 100 Hz | 200 Hz | 500 Hz |
| --- | --- | --- | --- |
| A tenth as strong, 20 mHz away | 9.4 | 9.0 | 7.0 |
| 0.3 as strong, 20 mHz away | 6.0 | 4.0 | 2.6 |
| As strong, 20 mHz away | 2.5 | 1.5 | 0.0 |
| 0.3 as strong, exactly the same frequency | 10.2 | 14.4 | 9.7 |

Two sources locked to one frequency, such as two hums from the mains, act as one. Two that each
run at their own pitch, such as two fans, do not: one MacBook microphone cannot tell them apart.
A second source can be noticed during the calibration, because one source keeps its level at the
MacBook microphone. Over the silent windows of both ear holds, at 200 Hz in 80 rooms:

| Condition | Level rose and fell by (median) | Rooms over 10% |
| --- | --- | --- |
| One source | 2% | 0% |
| One source, 3% noise per reading | 5% | 1% |
| One source straying 10 mHz per second | 2% | 0% |
| Second source a tenth as strong | 19% | 85% |
| Second source 0.3 as strong | 54% | 99% |

The session warns above 10%. It does not notice a source that moved afterwards. Calibrate again
after moving it.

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
