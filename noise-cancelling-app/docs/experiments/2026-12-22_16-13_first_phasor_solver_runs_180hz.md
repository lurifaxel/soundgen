# Experiment: first phasor solver runs at 180 Hz

## Status
- `done`
- Start time: 2026-12-22:16-13-00
- End time:   2026-12-22:16-23-11

- three solver runs: about 7 min 30 s
- raw-audio on/off/on check: about 2 min 20 s

## Purpose
First hardware test of the solve-then-track controller (ADR 0002).

## Hypothesis
If `run_phone_solve.py` solves for the anti-tone on the phone's shared clock, the 180 Hz level at the phone drops by at least 10 dB and stays there for 10 s, because the measured clock difference is well inside the simulated limit.

## Control
Placement, volumes, source frequency and amplitude, controller defaults (probe 0.02, max 0.06, 40 steps).

## Variable
Anti-tone solved and tracked, against the source alone.

## Primary Metric
180 Hz tone reduction at the phone, in dB.

## Stop Condition
Three solver runs, then one raw-audio check.

## Setup
- Device(s): MacBook Pro (M-series), Google Pixel 10 over USB with `adb reverse`, "Huset JBL Flip 6" over Bluetooth
- Signal type: steady 180 Hz sine
- Source settings: JBL Flip 6, physical volume not recorded, generated amplitude 0.04, 44.1 kHz
- Anti-noise settings: MacBook Pro Speakers, Mac output volume 100, 48 kHz
- Placement: phone on the desk about 10 cm from the JBL (user's estimate); nothing moved between runs. Distance to the MacBook speakers not measured.
- Hardware check: phone app in the foreground, both outputs listed by `sounddevice`, 180 Hz confirmed from raw audio for each speaker alone
- Commit hash: solver runs at `968e5e7`; `scripts/verify_phone_solve.py` was uncommitted at run time (committed as `ef39077`)

## Setup Command
`./.venv/bin/python scripts/prepare_phone_testbed.py`

## Run Command
`./.venv/bin/python scripts/run_phone_solve.py --source-output-device "JBL Flip 6" --anti-output-device "MacBook Pro Speakers"` (three times)

`./.venv/bin/python scripts/verify_phone_solve.py --server-root <checkout running the phone server>`

## Procedure
The solver measures the source, probes once, solves and tracks. The check holds the solved anti-tone and records 12 s of raw phone audio with it on, off and on again while the source keeps playing.

## Expected Failure Mode
Probe not visible, repeated recalibration, or a telemetry reduction that raw audio does not show.

## Artifacts
- `runs/phone_solve/20261222-161545/report.json`
- `runs/phone_solve/20261222-161821/report.json`
- `runs/phone_solve/20261222-162048/report.json`
- `runs/phone_solve_verify/20261222-162311/report.json`
- Raw WAVs stay on the rig Mac and are not committed (room audio).

## Results
Solver telemetry (source level about -39 dBFS in every baseline):

| Run | Median reduction while tracking | Lowest after the first tracking step |
|---|---|---|
| 1 | 44.4 dB | 22.4 dB |
| 2 | 40.0 dB | 18.0 dB |
| 3 | 37.0 dB | 20.2 dB |

In each run 33 of 34 tracking steps were at least 10 dB. The other one is measured before the anti-tone is applied.

Raw audio, 180 Hz level in one-second windows stepped by 0.5 s:

| Recording | Median | Median reduction | Worst window |
|---|---|---|---|
| anti on, first | -70.9 dBFS | 36.8 dB | 15.1 dB |
| anti off | -34.1 dBFS | (control) | |
| anti on, second | -68.7 dBFS | 34.6 dB | 28.2 dB |

Skeptic audit: 40 of 40 telemetry values distinct in each run, no exact zeros; the off recording holds between -35 and -34 dBFS.

Overall recorded loudness was -43.1 dBFS (on), -36.8 (off) and -35.1 (on). Other room noise dominated and differed between recordings.

## Decision
- `promote`

## Conclusion
The solver cancels a steady 180 Hz tone at the phone microphone on hardware. The raw-audio check was made once, on a fourth solve, not on each of the three runs, so the bar "10 dB for 10 s in all three runs, confirmed from raw audio" is met on telemetry for three runs and on raw audio for one.

## Next Step
Hold the anti-tone and move the phone 5, 10 and 20 cm from the solved spot to measure how far the reduction extends.

## Notes
The first on recording has one window at only 15 dB reduction; the cause is unknown.
