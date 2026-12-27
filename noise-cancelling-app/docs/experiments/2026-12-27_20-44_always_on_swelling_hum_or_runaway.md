# Experiment: tell a swelling hum from a runaway

## Status
- `done`, simulated. Not merged: it changes the runaway stop, which the listener has to approve.

## Purpose
The runaway stop ended 4 of 13 recorded hums, mostly because the hum itself swelled. Keep them going.

## Change
`always_on/growth.py`. "Louder" is measured against the loudest the hum has been with nothing of ours playing, not
only its level at the first anti-tone. Silencing is as before (3 s running, everything at once). If it is then gone,
the tone fades back in; a second time that tone is left alone; after 4 times in all the app ends. Speaker limit
unchanged.

## Method
The 13 hums of the speaker test note on the made-up Mac, 260 s each, `y` at 100 s, main against the change.
Throwaway script. Six half minutes counted from 20 s after the first anti-tone: "quieter" is some tone 3 dB or
more down at the made-up ears.

## Results
| | main | with the change |
| --- | --- | --- |
| quieter in all 6 half minutes | 4 | 5 |
| quieter in at least 5 | 5 | 8 |
| ended by the stop | 4 | 0 |

- Machine hum: ended by the stop before; now quieter in all 6, -6 dB at 102 Hz, -3 at 120 and 153.
- The recording with one tone louder (rec93): 148 Hz is 7 dB up at the made-up ears, but it is about 40 times
  fainter than the 100 Hz hum and comes and goes. The MacBook microphone shows no growth, so nothing is dropped.
- A tone that really grows because of the anti-tone (the Mac moved, 1.8 times) is dropped the second time.

## Limits
Made-up Mac and ears, as before. A real runaway can now sound twice for the few seconds it takes to be caught,
and up to four times over several tones, before all is silent for good.

## Decision
`keep` if the listener approves the changed stop.

## Next Step
Approval, merge, a real run.
