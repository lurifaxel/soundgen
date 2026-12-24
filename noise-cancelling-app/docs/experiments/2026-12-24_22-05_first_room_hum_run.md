# Experiment: how much quieter does a room's own hum get at each ear?

## Status
- `aborted`
- Start time: 2026-12-24:22-05-21 UTC
- End time:   about 22-10-00 UTC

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
The guided run stops by itself on a runaway, a stall or a step that fails.

## Setup
- Device(s): MacBook speakers and microphone, Pixel phone on USB. No camera.
- Signal type: the [steady hum just under 100 Hz](2026-12-24_22-02_unknown_hum_recording.md) in the room.
- Anti-noise settings: Mac volume 40 at the start. At most one tone.
- Commit hash: `b3f5333`
- Hardware check: the setup at 22:05 passed.

## Setup Command
```bash
python scripts/prepare_phone_testbed.py --mac-output-volume 40
```

## Run Command
Worked out from the options saved with the session:
```bash
python scripts/first_run.py --no-camera --debug --max-tones 1
```

## Procedure
The steps in [the first test](../first-test.md).

## Expected Failure Mode
The speakers are too weak near 100 Hz to reach 6 dB.

## Artifacts
- `runs/sessions/20261224-220521-618203/`

## Results
No reduction was measured.

| Time (UTC) | Event |
| --- | --- |
| 22:06:51 | left ear: readings unsteady (61% unexplained); repeated |
| 22:08:14 | one audio stall, then "the phone did not hear the right speaker"; repeated, both ears then read |
| 22:09:59 | "Put the phone down": stopped within a second, because of the stall |

The tone found was 99.92 Hz. Readings that did pass: `mac_scatter` 0.039 (0.09 to 0.11 in earlier runs),
ear misfit 4% and 6%. The Mac volume was 40 at 22:05:33 and 100 at 22:10:00, and the speakers' level at the
Mac microphone rose about five-fold between 22:08:05 and 22:08:44. No status flags.

## Decision
- `hold`: run again.

## Conclusion
The stall stopped the run. The volume change would also have made the later ear readings unusable. The
cause of neither is known. The hum is a good test noise.

## Next Step
The same run again, with the volume left alone and nothing else busy on the Mac.

## Notes
The run goes on after a stall or a volume change and only fails at cancelling, so the second ear is
measured for nothing.
