# Experiment: judging the settings by ear, one hum at a time

## Status
- `done`. A real run read afterwards, a change rehearsed, and an estimate. All but the run are simulated.

## The real run
2026-12-27 21:46 UTC, main at 0d068fd, machine hum, `always-on-20261227-2146.zip`, 4.5 minutes. 102.3 and 120 Hz
taken at 16 s, 153.5 Hz later, playing from 30 s at half strength (0.022, 0.008, 0.005 of full scale). `n` five
times; each moved all hums at once, and after four all were left alone. The listener: "Hum off. Don't think it
worked at all, not sure it tried?"

## Change
The first `n` starts one hum at a time, loudest as heard first, at full strength, others silent. Each keeps its own
answer. The screen names the hum and setting. The speaker limit is unchanged. On the made-up Mac with 102, 120 and
153 Hz each could be kept or moved by itself, and the right setting gave -10 dB on that tone, a wrong one +1.

## What could be heard
Change in dB(A) of the whole sound if the taken tones were cancelled perfectly (half strength, full strength, all
gone). Computed from the played file; the other Mac's speaker and the room are not in it, except in the second row,
which is shaped by the levels the MacBook heard. Throwaway script.

| Sound | half | full | gone |
| --- | --- | --- | --- |
| machine hum, the file | -0.8 | -1.0 | -1.2 |
| machine hum, as the Mac heard it | -1.9 | -2.3 | -2.7 |
| transformer-120Hz | -2.1 | -2.7 | -3.1 |
| buzz-150Hz | -1.2 | -1.5 | -1.7 |
| other recorded sounds | 0 to -0.1 | 0 to -0.1 | 0 to -0.1 |
| a pure 150 Hz tone | -6 | -10 | - |

## Decision
`keep` the change. Do not use the machine hum as a first test by ear.

## Conclusion
About 2 dB on the whole sound is at the edge of what a listener notices. None of the playable recordings is much
better. A fair first test is a pure tone (the noise player's "Other pitch").

## Limits
No microphone at the ears. One setting for both speakers; the two ears may need different ones at some pitches.

## Next Step
A real run with a pure tone, pressing `n` to see the one-at-a-time tries. Use the per-ear findings of the
calibration work when they come.
