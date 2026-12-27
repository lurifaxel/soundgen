# Experiment: can always-on get going on real, wavering hums?

## Status
- `done`. A real run (read afterwards) and simulation.

## Purpose
On the machine hum the speaker test never passed. Make it, and measure how many recorded hums get quieter.

## The real run
2026-12-27 19:55 UTC, main at 1b7dc45, `sounds/machine-hum-120Hz.wav` from the other Mac, run log in
`always-on-20261227-1955-hum.zip`. 102 Hz (0.0052) and 120 Hz (0.0018) taken at 18 s. The test of 102 Hz failed at
26 and 54 s ("something else was too loud"): the two tries differed by more than 0.25 of the path. 120 Hz never got
a turn and nothing played. The listener: "keep getting this 'something else was too loud just then: trying again
later'". The simulation made beforehand showed the same failure.

## Changes
- All new hums are tested together. Each turn is compared with the quiet turns around it and rounds are averaged
  until sure enough, growing louder only if needed, never above the usual limit (`always_on/speaker_test.py`).
- An unsure hum waits (20 s, doubling) without blocking others; what plays keeps playing. The spread is logged.
- A path read while the anti-tone fades in is used only if near the tested one, and after an unsure test only
  part of the way. Before, a wavering hum could turn the path by 80 degrees and set off the runaway stop.
- Fixed a crash when listening alone with a tone only just fading in.

## Method
The live app on the made-up Mac, 150 s each, `y` at 100 s: the machine hum at the levels the MacBook heard, and 12
of the recorded home hums with a tone at 90 to 160 Hz (every fourth), loudest tone at 0.005. Throwaway script.
"Quieter": some tone 3 dB or more down at the made-up ears over the last 30 s, playing at least half of it.

## Results
| | main before | after |
| --- | --- | --- |
| hums with any anti-tone | 4 of 13 | 11 of 13 |
| median time to the first | 59 s | 28 s |
| quieter by 3 dB or more at the end | 1 | 7 |
| ended by the runaway stop | 2 | 4 |

- The four stops after: the machine hum, and three recordings. In the two looked at, the recording itself grew or
  swung in level by more than the stop's 1.6 times, with a path error on top (22 degrees in one, 40% in size in the other).
- One recording had one tone 6 dB louder at the made-up ears while another was quieter.
- The same sequence as the first real run still gives -10 dB after `y` and comes back after stalls.

## Limits
Made-up Mac: speaker paths about the measured size, ears taken to need the profile's guess times 1.2 at 0.3 rad.
The machine hum got quieter before it was stopped, but counts as not.

## Decision
`tune`

## Conclusion
The test now passes on wavering hums. The next thing in the way is the runaway stop on hums that swell by themselves.
The stop was left as it was.

## Next Step
A real run on the machine hum. Then tell a hum's own swell from a runaway without making the stop slower or looser.
