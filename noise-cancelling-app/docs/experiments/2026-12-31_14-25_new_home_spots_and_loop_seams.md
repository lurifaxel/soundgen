# Experiment: what can be done with the new home spots? (simulated)

## Status
- `done`. On the main Mac, 2026-12-31, about 14:13 to 14:30 UTC. Nothing was played or recorded. Written after the runs.
- Commit 4f99ca5d. Recordings: the ten 10 s spots saved 28 and 31 December in `home-recordings/`, not in git.

## Purpose
Whether anything can be done about the new spots (dehumidifier; a second home's laundry room, hall, bathroom and
living room), beyond the hunter's verdict.

## Method
`score_hums`, `simulate_continuous`, `simulate_live_ears`, `predictability`, `simulate_airy --rooms 4` (with and
without `--learned`), a spectrogram, and throwaway scripts for levels, masking and seam-free following.
Levels are dBFS at the phone, not sound pressure.

## Results
dB(A) off the whole sound, simulated. "A level" is the whole recording, "loud" the 95th percentile of 50 ms
pieces over the 20th. "Rush only" is what a filter learned from the sound gets with a wired microphone by the
noise 2 m away and a 3 ms delay (Mac / speakers by the head): hardware we do not have, one noise source assumed.

| Spot | A level | loud | What it seems to be | Every tone cut | Ear mode | Rush only |
| --- | --- | --- | --- | --- | --- | --- |
| dehumidifier | -94 | +4 | steady rush, 100 and 87 Hz | 0.5 | 0.0 | 2.0 / 2.7 |
| laundry 1 | -82 | +11 | talk or activity | 0.0 | 0.0 | 2.5 / 4.1 |
| laundry 2 | -77 | +10 | talk | 0.0 | 0.0 | 3.7 / 7.1 |
| laundry 3 | -77 | +4 | rush, weak 782 Hz | 0.0 | -0.1 | 2.9 / 5.0 |
| hall 1 | -89 | +5 | faint rush, clicks | 0.1 | 0.0 | 1.8 / 2.6 |
| hall 2 | -67 | +22 | loud sharp sounds, falling calls | 0.0 | 0.0 | 0.1 / 0.1 |
| bathroom 1 | -91 | +7 | voices, weak 100 Hz | 0.5 | 0.0 | 2.6 / 3.6 |
| bathroom 2 | -88 | +9 | voices, weak 100 Hz | 0.1 | 0.0 | 3.1 / 5.6 |
| living room 1 | -80 | +11 | music-like notes, voices | 0.2 | 0.0 | 1.7 / 2.4 |
| living room 2 | -82 | +12 | the same | 0.3 | 0.0 | 1.8 / 2.6 |

- What each spot "seems to be" is read from levels and spectrograms. Nobody listened.
- Prediction from the Mac's microphone alone, 200 to 10 ms: at most 2.0 dB (living room 1), else under 1.
- Continuous following: 0.0 to 0.3 on all ten.
- Masking (the app's soft noise shaped to each, 6 dB(A) over the quiet level): the share of time a sound stands
  6 dB over its background goes from 40 to 2% (laundry 2), 29 to 2% and 28 to 6% (living room), 42 to 22% (hall 2).
  It makes the room louder.

### Looped short recordings hid what following does
The desk loops a recording shorter than its run. A tone at 99.94 Hz jumps about 150 degrees at each 10 s seam.

| Tones of the spot | Looped | Unbroken |
| --- | --- | --- |
| dehumidifier, bare tones: main tone, left / right ear | -0.2 / -0.1 | 33.8 / 24.4 |
| dehumidifier, tones + looped rest: main tone | 0.3 / 0.4 | 23.3 / 18.6 |
| bathroom pump (27 Dec), tones + looped rest: main tone | -0.3 / -0.3 | 19.3 / 17.6 |
| the same: whole sound, unweighted dB | -0.2 | 5.1 |

"Unbroken" is a constant-amplitude fit of the steady tones, run on without a seam, plus the rest of the recording
looped. In dB(A) these still give only 0.3, as 100 Hz counts for little there. The fit assumes the tone holds
beyond the 10 s heard. On the five other new takes with a 95 or 100 Hz tone, cutting it gives at most 0.4 dB
unweighted, so the new-spot conclusion stands.

Corrected later: with the fix in the desk the drones fade 14 to 16 dB, not the 17 to 23 dB of this hand-made
check ([looping without broken tones](2026-12-31_14-35_looping_without_broken_tones.md)).

## Limits
10 s each; made-up desk; the desk scales each recording so that the speakers have room, and real 100 Hz output
and the Mac microphone's hearing of a faint tone are not tested. The rush figures also loop the recordings.

## Decision
- `discard` cancelling for the 31 December spots.
- `tune` the simulator before trusting ear-mode scores of 10 s spots.

## Conclusion
None of the new spots has a hum to cancel; they are voices, music and faint rush. The steady 100 Hz drones of the
pump and dehumidifier can probably be faded, against what the looped scores (also on 27 December) said.

## Next Step
When the hardware is back, try ear mode on the pump or dehumidifier. Have the desk continue steady tones across
a seam. The person may listen to `runs/masking-previews-20261231/` (each file: the spot, then the spot masked).
