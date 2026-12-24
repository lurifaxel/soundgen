# Experiment: what is in the fan noise, and keeping it for later

## Status
- `done`
- Start time: 2026-12-24:21-14-49 UTC
- End time:   60 s later

Written after the recording, which was made at the person's request when a fan sound started.

## Purpose
Keep a recording of the fan to replay in simulations, and see whether it has tones the app could cancel.

## Hypothesis
None was written down.

## Control
Nothing played. Mac volume 40. No experiment was running.

## Variable
None. One recording, compared with the [21:10 room check](2026-12-24_21-10_room_sound_check_new_room.md).

## Primary Metric
Steady tones at least 20 dB above their surroundings.

## Stop Condition
One 60 s recording.

## Setup
- Device(s): MacBook (M1 Pro) microphone and the phone microphone. The second room.
- Signal type: a fan sound of unknown source.
- Commit hash: `b3f5333`

## Setup Command
None.

## Run Command
Not kept here: an ad hoc recording script, then `find_tones` with default settings on the full 60 s and on
each 3 s slice.

## Procedure
Record both microphones, find tones.

## Expected Failure Mode
Mostly broadband noise, with no tone to lock on to.

## Artifacts
- `runs/reference_sounds/2026-12-24_fan_axel_second_room/` on the Mac only: `mac.wav`, `phone.wav`, `README.txt`

## Results
RMS -57.7 dBFS on both microphones, about 14 dB above the Mac's -72.0 at 21:10. Much of the energy is below
60 Hz.

| Tone | Mac: level, prominence, slices | Phone: level, prominence, slices |
| --- | --- | --- |
| 100.0 Hz | -67 dBFS, 39 dB, 20 of 20 | -73 dBFS, 38 dB, 20 of 20 |
| 124.7 Hz | -76 dBFS, 29 dB, 17 of 20 | -81 dBFS, 28 dB, 10 of 20 |
| 166.3 Hz | -77 dBFS, 29 dB, 19 of 20 | -78 dBFS, 30 dB, 18 of 20 |

The phone also found weak tones at 640 and 666 Hz.

## Decision
- `hold`: kept as a reference recording.

## Conclusion
There are tones to cancel at 100, 125 and 166 Hz. The broadband part is out of reach of a tone follower.
The phone hears 100 Hz, so the hum noted at 21:10 is a sound in the room. That it is not the Mac's own fan
is a judgement from low load and no thermal warning; fan speed could not be read.

## Next Step
Replay the recording in a simulation of these three tones.

## Notes
None.
