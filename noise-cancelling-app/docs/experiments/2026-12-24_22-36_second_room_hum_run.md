# Experiment: the room hum again, after the fixes

## Status
- `aborted`
- Start time: 2026-12-24:22-36-51 UTC
- End time:   2026-12-24:22-41-44 UTC

Written after the run, which the person started themselves.

## Purpose
[Milestone 1](../roadmap.md): one real room noise, head still.

## Hypothesis
6 dB quieter at both ears (the proposed pass mark).

## Control
The same Mac, phone, person and room throughout.

## Variable
Anti-tones on against off. Never reached.

## Primary Metric
How much quieter each ear gets, in dB.

## Stop Condition
The guided run's own checks, or the person.

## Setup
- Device(s): MacBook speakers and microphone, Pixel phone on USB. No camera. A bathroom.
- Signal type: the room's hum at 99.92 Hz.
- Anti-noise settings: Mac volume 40, the app allowed up to 75. One tone.
- Commit hash: `8633a36`

## Setup Command
```bash
python scripts/prepare_phone_testbed.py --mac-output-volume 40
```

## Run Command
```bash
python scripts/first_run.py --no-camera --debug --max-tones 1 --max-volume 75
```

## Procedure
The steps in [the first test](../first-test.md).

## Expected Failure Mode
Test tones too faint at 100 Hz.

## Artifacts
- `runs/sessions/20261224-223651-004291/`

## Results
| Time (UTC) | Volume | What happened |
| --- | --- | --- |
| 22:37:41 | 40 | the sound stalled in the speaker test; noticed at once and redone |
| 22:38:07 | 40 | at twice the level the speakers sounded 22% different |
| 22:38:15 | 40 | left ear passed (18% unexplained, limit 30%) |
| 22:38:59 | 40 | right ear failed (85% unexplained, too faint); the app went to 75 and started over |
| 22:40:12 | 75 | left ear failed (71%) |
| 22:40:59 | 75 | left ear failed (75%); the person stopped |

No reduction was measured. `summary.txt` was written.

## Decision
- `tune`

## Conclusion
Changing the volume mid-run threw away a good reading and led to unsteady ones. The messages called it
"too quiet" and suggested the volume already in use.

## Next Step
One volume for the whole run, chosen from the saved holds.

## Notes
Why readings turn unsteady at 75 is not yet known.
