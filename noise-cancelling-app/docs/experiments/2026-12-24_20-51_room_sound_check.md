# Experiment: is the room's own sound enough to cancel?

## Status
- `done`
- Start time: 2026-12-24:20-51-28 UTC
- End time:   30 s later

Written after the recording, which was made at the person's request.

## Purpose
Decide whether the sound already in the room can serve as the noise for [the first test](../first-test.md).

## Hypothesis
None was written down. The person had noted that the sound is quite faint.

## Control
Nothing played. Mac volume 40.

## Variable
None: one recording.

## Primary Metric
A steady tone at least 20 dB above its surroundings, which is what the app picks up by default.

## Stop Condition
One 30 s recording.

## Setup
- Device(s): MacBook microphone and the Pixel phone on USB, recording at once.
- Signal type: whatever was in the room.
- Commit hash: not recorded; the checkout was on main.
- Hardware check: no zero-filled stretches in either recording.

## Setup Command
None beyond the testbed already running.

## Run Command
A throwaway recording and analysis script, not kept, using `listen.tones.find_tones`.

## Procedure
Record 30 s; find tones at 20 and 10 dB prominence; follow each peak over ten 3 s windows.

## Expected Failure Mode
No tone stands out enough to lock on to.

## Artifacts
- `runs/room_check/20261224-205128/` (on the Mac only)

## Results
Measured. No steady tone at 20 dB on either microphone. Levels of the two microphones cannot be
compared with each other.

| Peak | Where | Prominence | Above background, 3 s | Level spread over 3 s windows |
| --- | --- | --- | --- | --- |
| 100 Hz | phone | 19.6 dB | 9 dB | 4 dB, pitch steady to 0.2 Hz |
| 300 Hz | phone | 19.9 dB | 14 dB | 15 dB |
| 67 Hz | Mac | 18.6 dB | 11 dB | 8 dB |
| 100 Hz | Mac | 13.6 dB | 5 dB | 9 dB |

The 100 Hz hum was about 23 dB weaker at the Mac than in the quiet test earlier that evening.

## Decision
- `discard`: not usable as the noise.

## Conclusion
The room is too quiet for the test. A drop at the ears could show only a few dB before the tone is lost
in the microphones' own noise. That this is the limit is an estimate from the levels above.

## Next Step
A louder steady source, between 200 and 800 Hz, then check again.

## Notes
The phone was on the USB cable, so electrical hum in the phone is not ruled out for its 100 Hz.
