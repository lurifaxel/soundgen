# Experiment: one clean tone, quiet by itself, quickly and every time

## Status
- `done`, simulated and computed from saved measurements. Not yet run on the Macs.

## Purpose
The listener: "Way too slow and too much work for me". The goal for always-on is now one steady tone at 90 to
160 Hz that gets clearly quieter with no key press.

## Changes
- A tone 15 dB above everything from 40 to 1000 Hz and steady within 10% is taken after 4 s, not 16.
- A clean tone's speaker test ends after one round, about 3 s. Fade-in 2.5 s.
- The loudest hum plays at full strength from the start, not half. The speaker limit is unchanged.
- While playing, the hum estimate takes in a quarter of each reading, so that a wrong path settles, not swings.
- `RESULT: PASS` or `FAIL` at the end of each run (`always_on/verdict.py`), `--seconds` and `--expect`.

## Method
1. Strength, from 34 saved measurements at the listener's desk (100 and 150 Hz, `ear-data.zip`): the change at the
   ears under `start_guess`. The table was fitted to these, so it is hopeful.
2. 100 starts on the made-up Mac per set, main against the change: 92 to 158 Hz (near the measured pitch for the
   desk set), levels 0.0015 to 0.008, random speaker paths, hiss, one nudge of the Mac of up to 0.2 ms.
3. 20 runs each of made-up music and `flite` speech: windows the quick way would have taken.

## Results
| Strength | 3 dB quieter or more | 6 dB or more | 1 dB louder or more |
| --- | --- | --- | --- |
| 0.5 (before) | 41% | 12% | 3% |
| 1.0 | 91% | 44% | 3% |

| Starts | quieter at the end | louder at the end | ever 3 dB louder | first clear |
| --- | --- | --- | --- | --- |
| desk, main | 37% | 0% | 0% | 31 s |
| desk, change | 84% | 2% | 0% | 11 s |
| made-up rooms, main | 13% | 11% | 4% | 31 s |
| made-up rooms, change | 36% | 16% | 11% | 11 s |

- 99 of 100 played; one was too loud for the speakers to answer. The quick way took nothing in 4640 windows of
  speech or music.
- A larger nudge (up to 0.5 ms) lowered the desk figure to 69%: the path is not read again once faded in.
- A saved speaker path cannot replace the test: the two real 150 Hz runs read paths 113 degrees apart.

## Limits
No ears and no real Mac. The desk figures hold for that desk and seat; the made-up rooms say what a new one may give.
`RESULT` says the app started and stayed on, not that anything was heard.

## Decision
`keep`

## Next Step
Unattended: a pure tone from the other Mac, `always_on.py --seconds 60 --expect 150`. Ears only after it passes.
