# Experiment: speaker clock check at 180 Hz

## Status
- `done`
- Start time: 2026-12-22:16-05-00
- End time:   2026-12-22:16-11-00

- script and note: 1 min
- first run failed on a capture path relative to the server's checkout: 1 min
- measurement run: about 5 min

## Purpose
Find out whether `run_phone_solve.py` can work with this speaker pair. ADR 0002 says it fails in simulation above about 0.015 Hz source/anti difference.

## Hypothesis
If each speaker plays 180 Hz alone, their frequencies measured on the phone's sample clock differ by less than 0.015 Hz, because both devices run from crystal clocks.

## Control
Phone, speakers, placement and volumes.

## Variable
Which speaker plays. Source and anti alternate, two rounds each, 60 s per phase.

## Primary Metric
Source minus anti frequency offset on the phone clock, in Hz.

## Stop Condition
Stop after two rounds. Do not run the solver if the difference exceeds 0.015 Hz.

## Setup
- Device(s): MacBook Pro (M-series), Google Pixel 10 over USB with `adb reverse`, "Huset JBL Flip 6" over Bluetooth
- Signal type: steady 180 Hz sine
- Source settings: JBL Flip 6, physical volume not recorded, generated amplitude 0.04, 44.1 kHz
- Anti-noise settings: MacBook Pro Speakers, Mac output volume 100, 48 kHz
- Placement: phone on the desk about 10 cm from the JBL (user's estimate); nothing moved between runs. Distance to the MacBook speakers not measured.
- Hardware check: phone app in the foreground, both outputs listed by `sounddevice`, 180 Hz confirmed from raw audio for each speaker alone
- Commit hash: `b12c61a` plus the then-uncommitted measurement script (committed as `968e5e7`)

## Setup Command
`./.venv/bin/python scripts/prepare_phone_testbed.py`

## Run Command
`./.venv/bin/python scripts/run_speaker_clock_check.py --server-root <checkout running the phone server>`

## Procedure
Raw 4 s capture per speaker for the single-peak check, then a straight-line fit of the shared-clock telemetry phase over 60 s.

## Expected Failure Mode
A second peak near 180 Hz, a phase that jumps, or a difference above 0.015 Hz.

## Artifacts
- `runs/speaker_clock_check/20261222-160619/report.json`

## Results
| Speaker alone | Strongest peak | Offset on the phone clock (two rounds) | Telemetry level | Phase residual RMS |
|---|---|---|---|---|
| JBL (source) | 180.0 Hz, 7 dB above the next peak (46 Hz room noise) | -0.0012, -0.0011 Hz | -40 dBFS | 0.6 to 0.9 deg |
| MacBook (anti) | 180.0 Hz, 33 dB above the next peak | -0.0019, -0.0021 Hz | -27 dBFS | 0.4 to 0.5 deg |

Source minus anti: 0.0008 and 0.0010 Hz. The speakers were measured one after the other, not at the same time.

## Decision
- `promote`

## Conclusion
Clock difference is about 15 times inside the simulated limit. At equal amplitude the MacBook is about 13 dB louder at the phone, so the anti-tone has enough authority.

## Next Step
Run the solver.

## Notes
Raw capture files are written by whichever checkout runs the phone server, hence `--server-root`.
