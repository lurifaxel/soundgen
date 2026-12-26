# Experiment: fewer clicks and waits in user mode

## Status
- `done`, from axel's two starts, the code's constants and the fake desk. Nothing played.

## Purpose
axel's first start took 63.5 s to quiet and the second 19.3 s (`runs/user/`, as reported by the coordinator;
not read here). axel asked for no needless clicks. The aim for a saved start is under 10 s.

## Changed
- No "put the phone down" step: quiet starts when the right ear is measured.
- No pause before the speaker test, and the hum check of a first start listens 4 s, not 6.
- The camera opens beside the listening and the speaker test, instead of before them.
- A saved start runs two rounds of the speaker test, not three. If they disagree with what is saved, ear mode
  tests again with all three before refusing it, as before.
- With no hum, it waits and starts by itself.
- The log now says why the camera gave nothing (`events.jsonl`, `camera/events.jsonl`, `runs/user/app.log`).

The times in `hassle.steps` are when each thing was asked for: in the first start, 21.6 s is when the code was
shown, so the 15 s after it were axel scanning, not the app.

## Results
The user, ear mode and camera tests pass on the fake desk. Expected for a saved start, from the constants: about 4 s
until enough has been heard, 6.3 s of speaker test, 1.2 s reading the noise's level and 1 s to begin following, so
about 12 to 13 s. Not measured on the Mac. A first start loses the put-down step (about 6 s in axel's) and about 7 s
of pauses and listening.

## Limits
Under 10 s needs a shorter speaker test, and how far its readings scatter with one round is not known on the Macs.
Whether starting the camera during the speaker test disturbs the sound there is not known either.

## Decision
`tune`

## Next Step
A saved start on the Mac: `hassle.seconds_to_quiet` and `saved fits` (`apart`) in `report.json`.
