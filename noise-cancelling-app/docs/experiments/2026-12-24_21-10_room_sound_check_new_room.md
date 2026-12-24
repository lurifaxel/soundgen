# Experiment: is the sound in a second room enough to cancel?

## Status
- `done`
- Start time: 2026-12-24:21-10-27 UTC
- End time:   30 s later

Written after the recording, which was made at the person's request.

## Purpose
The [first room](2026-12-24_20-51_room_sound_check.md) was too quiet. Can this one serve as the noise for
[the first test](../first-test.md)?

## Hypothesis
None was written down.

## Control
Nothing played. Mac volume 40.

## Variable
The room.

## Primary Metric
A steady tone at least 20 dB above its surroundings.

## Stop Condition
One 30 s recording.

## Setup
- Device(s): MacBook microphone. The phone was locked and did not record.
- Signal type: whatever was in the room.
- Commit hash: `b3f5333`
- Hardware check: no zero samples in the recording.

## Setup Command
None.

## Run Command
`room.py` and `an.py` as written out in the [first room's note](2026-12-24_20-51_room_sound_check.md), with
`an.py` pointed at this folder. `find_tones` with its default settings was also run on each 3 s slice.

## Procedure
Record 30 s, find tones, follow each peak over ten 3 s windows.

## Expected Failure Mode
No tone stands out enough to lock on to.

## Artifacts
- `runs/room_check/20261224-211017/` (on the Mac only)

## Results
Measured with the Mac microphone only. Overall -72.0 dBFS RMS.

| Peak | Level | Prominence | Level spread over 3 s windows | Pitch range |
| --- | --- | --- | --- | --- |
| 100.0 Hz | -70 dBFS | 41 dB | 2 dB | 0.02 Hz |
| 200 Hz | -99 dBFS | 19 dB | 5 dB | 0.24 Hz |

The 100 Hz tone was found in all ten 3 s slices, 31 to 34 dB above its surroundings.

## Decision
- `promote`: run the first test on it, with one tone.

## Conclusion
The app can lock on to 100 Hz here.

## Next Step
`python scripts/first_run.py --no-camera --debug --max-tones 1`

## Notes
Without the phone's recording it is not known whether the hum is sound or electrical noise in the Mac. An
earlier simulation suggests only 1 to 6 dB of reduction around this pitch.
