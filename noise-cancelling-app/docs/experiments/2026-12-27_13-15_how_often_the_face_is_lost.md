# How often the camera loses the face, and what happens then (from saved camera logs)

## Status
- `done`. Cloud container, 2026-12-27, about 13:05 to 13:15 UTC. Written after reading the logs. Nothing played.

## Method
`camera/events.jsonl` of 11 ear mode and 7 app runs of 2026-12-26. A frame without ears counts as lost. Time within
2 s of the phone being in view is left out (it is at an ear then, hiding the face).

## Results

| | time outside phone use | lost | spells of 0.3 s or more (away from the phone) |
| --- | --- | --- | --- |
| all 18 runs | 1306 s | 8.6% | 13 under 1 s, 24 of 1 to 3 s, 4 longer (longest 37 s) |
| without `-211541` | 1154 s | 2.6% | 6 under 1 s, 10 of 1 to 3 s, 1 longer (longest 4 s) |

`runs/live-ears/20261226-211541` alone was lost 55% of its time, with one spell of 37 s. The log does not say why.

## What the app does then, by the code
- One measured place at each ear (the default): the aim does not use the camera, so the anti-tones go on unchanged.
  The turning down of high tones stays as it was.
- Several places (`w`, five positions, `--spots`): the last aim is held for 20 readings (about 12 s), then the
  anti-tones are silenced, in one step. The camera's place counts as unknown after 1 s without a face.

## Decision
`discard` building more. It changes nothing in the default mode, and short spells are already bridged.

## Next Step
If `--spots` becomes the normal way, fade instead of cutting when the face stays lost.
