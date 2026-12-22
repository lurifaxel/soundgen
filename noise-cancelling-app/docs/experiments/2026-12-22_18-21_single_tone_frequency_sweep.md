# Experiment: single-tone cancellation from 80 to 500 Hz

## Status
- `done`
- Start time: 2026-12-22:18-21-00
- End time:   2026-12-22:18-31-00

- five frequencies, about 2 min each

## Purpose
Find where the solve-and-hold method works, not only at 180 Hz.

## Hypothesis
If the source frequency changes, the reduction at the phone will stay at least 10 dB wherever the MacBook speaker can produce the tone.

## Control
Placement, volumes, source amplitude 0.04.

## Variable
Frequency.

## Primary Metric
Median tone reduction in raw phone audio, anti-tone on against off.

## Stop Condition
One run per frequency.

## Setup
- Device(s): MacBook Pro, Pixel 10 (adb), "Huset JBL Flip 6" (Bluetooth), phone about 10 cm from the JBL; nothing moved
- Signal type: single sine
- Source settings: amplitude 0.04, JBL physical volume not recorded
- Anti-noise settings: MacBook Pro Speakers at system volume 100, amplitude limit 0.15
- Commit hash: `1b8d5a8` plus uncommitted work that became `cafd2ae`
- Hardware check: tone from each speaker alone seen at the phone before the sweep

## Setup Command
`./.venv/bin/python scripts/prepare_phone_testbed.py`

## Run Command
`./.venv/bin/python scripts/verify_phone_solve.py --frequency-hz <f> --max-anti-amplitude 0.15 --capture-sec 8 --server-root <checkout running the server>`

## Procedure
Solve, hold the anti-tone without further correction, record with it on, off and on.

## Expected Failure Mode
Probe invisible, or no reduction in raw audio.

## Artifacts
- `runs/phone_solve_verify/20261222-{182337,182512,182708,182902,183056}/report.json`

## Results
| Frequency | Reduction, first / second on recording |
|---|---|
| 80 Hz | 19.9 / 19.1 dB |
| 120 Hz | 24.2 / 14.3 dB |
| 250 Hz | 45.4 / 42.2 dB |
| 350 Hz | 35.8 / 29.6 dB |
| 500 Hz | 24.0 / 16.7 dB |

## Decision
- `promote`

## Conclusion
Every frequency tried exceeds 10 dB. The second recording is usually a little worse, as expected for a held anti-tone that is no longer corrected. A test run that sent commands to the live server overlapped the 120 Hz run. A clean rerun (`20261222-192839`) gave 46.6 / 36.9 dB, which replaces that row.

## Next Step
Several tones at once.

## Notes
250 Hz also lowered the overall recording level by 13 dB.
