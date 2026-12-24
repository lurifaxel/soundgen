# Experiment: is a hum of unknown origin a good first room noise?

## Status
- `done`
- Start time: 2026-12-24:22-02-06 UTC
- End time:   60 s later

Written after the recording, which was made at the person's request.

## Purpose
Keep a recording of the hum to replay in simulations, and see whether it suits
[milestone 1](../roadmap.md): one real room noise, head still.

## Hypothesis
None was written down.

## Control
Nothing played. Mac volume 40.

## Variable
None. One recording, compared with the [fan](2026-12-24_21-14_fan_reference_recording.md).

## Primary Metric
A steady tone at least 20 dB above its surroundings, and how much its pitch and level move.

## Stop Condition
One 60 s recording.

## Setup
- Device(s): MacBook microphone and the phone microphone. Where the phone lay is not known.
- Signal type: a steady hum in the room, source unknown.
- Commit hash: `b3f5333`
- The automated test suite was running on the Mac during the recording.

## Setup Command
None.

## Run Command
The fan note's [`ref.py`](2026-12-24_21-14_fan_reference_recording.md#run-command) with the folder name and
the README's first line changed. From a scratch folder, with `L=0` (phone unlocked):

```bash
sed -e "s#out=R/'runs/reference_sounds/2026-12-24_fan_axel_second_room'#out=R/('runs/reference_sounds/'+now.strftime('%Y-%m-%d_%H%MZ')+'_room_with_a_hum_of_unknown_origin')#" -e 's#Reference recording: a fan-like sound that had just started, second room of 2026-12-24.#Reference recording: room with a hum of unknown origin (steady hum, no obvious source).#' ref.py > hum.py
PYTHONDONTWRITEBYTECODE=1 <repo>/noise-cancelling-app/.venv/bin/python hum.py $L
```

## Procedure
Record both microphones, find tones on the full 60 s and on each 3 s slice.

## Expected Failure Mode
The tone is too weak or wanders.

## Artifacts
- `runs/reference_sounds/2026-12-24_2202Z_room_with_a_hum_of_unknown_origin/` on the Mac only: `mac.wav`,
  `phone.wav`, `README.txt`

## Results
| | Mac | Phone |
| --- | --- | --- |
| Overall RMS | -70.4 dBFS | -69.8 dBFS |
| 99.87 Hz | -69 dBFS, 46 dB prominence | -72 dBFS, 46 dB prominence |
| Its pitch range over 20 slices | 0.04 Hz | 0.03 Hz |
| Its level spread | 2.0 dB | 1.2 dB |

Weak tones at 147 and 200 Hz show on the full 60 s. The phone also found 200 Hz in 19 of 20 slices, about
18 dB under the 100 Hz tone.

## Decision
- `promote`: use it for milestone 1.

## Conclusion
One strong, steady tone the app can lock on to. About as strong at 100 Hz as the fan, with 13 dB less
overall. The microphones are not calibrated against each other, so their levels say nothing about where in
the room the hum is loudest.

## Next Step
`python scripts/first_run.py --no-camera --debug --max-tones 1`

## Notes
That it comes from something on the mains is a guess from its pitch. The MacBook speakers are weak at this
pitch.
