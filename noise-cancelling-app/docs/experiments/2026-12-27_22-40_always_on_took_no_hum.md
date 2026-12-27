# Experiment: always-on on the machine hum, after the safety stop

## Status
- `done`. 2026-12-27, 21:37 to 21:39 UTC. Run by the user; read from the saved run.

## Purpose
Does always-on now quiet the [recorded machine hum](2026-12-27_21-00_always_on_on_a_recorded_machine_hum.md)?

## Method
`sounds/machine-hum-120Hz.wav` from the other Mac at volume 60. `python scripts/always_on.py`, main at 2028eaf.
Run `runs/always-on/20261227-213741-243632`.

## Results
The user: "Don't think 1 worked at all?"

- No hum was taken in 97 s, so no speaker test ran and no anti-tone played.
- No stalls or errors. Off and on were pressed.
- The other Mac's player said it was sounding throughout.

## Limits
The run saves no level at the microphone when it takes no hum, so why is not known. Whether the hum was heard well,
and whether the Mac had moved, was not noted. The rule that picks hums had not changed since the run that found this
file's 102 Hz at -45 dBFS.

## Decision
`repeat`

## Conclusion
The run says nothing about the safety stop or the speaker test.

## Next Step
Repeat with `scripts/hum_check.py` first. Save the strongest pitches and their levels even when none is taken.
