# Experiment: how many fridges and freezers does continuous following reach? (simulated)

## Status
- `done`. Cloud container; nothing was played. 2026-12-27, about 10:40 to 11:15 UTC. Written after the runs.

## Purpose
Fridges and freezers are the best real target
([2026-12-27_10-30](2026-12-27_10-30_which_home_devices_can_we_cancel.md)): 6 of 34 are 1 dB(A) quieter today.
How many does `--continuous` reach, what holds the rest back, and can the biggest cause be fixed?

## Method
32 fridge and freezer recordings (15 of the new ones, 17 earlier ones with fridge or freezer in the title; not quite
the 34 of that note), desk "paths off" of `simulate_continuous`, dB(A) at both ears. Ceiling: the five strongest
tones from 90 to 450 Hz taken out perfectly (`score_hums` low5). Then one follower setting changed at a time.

## Results
| 32 recordings | at least 1 dB | at least 3 dB | mean dB |
| --- | --- | --- | --- |
| Ear mode today | 6 | 1 | |
| Continuous following | 17 | 4 | 1.47 |
| Ceiling | 20 | 5 | 1.75 |

**What holds the rest back**
- 11 have a ceiling under 1 dB and stay under it: 5 airy noise, 4 tones above 450 Hz, 2 too many tones.
- Only 4 have a ceiling of 1 dB or more and are missed (two of them borderline, 1.0 and 1.1).
- The largest shortfall is 501131 (1.7 of 5.1 dB): its 195 Hz tone's strength changes two- to threefold within a
  quarter second, which a follower about 0.1 s behind cannot keep up with.

**Settings tried** (1 dB / 3 dB): no difference from allowing any loudness, no runaway guard, or a higher per-tone
limit. Faster or slower gain, a longer window, a lower tone floor or no pitch following: same or worse.

| Change | at least 1 dB | at least 3 dB | mean dB |
| --- | --- | --- | --- |
| Window 0.25 s and pitch followed 3x faster | 19 | 4 | 1.56 |
| Up to 8 tones | 19 | 4 | 1.55 |
| Both, up to 10 tones | 20 | 4 | 1.64 |

The first of these on the 142 new recordings: 29 instead of 28 (paths exact), 29 instead of 27 (paths off).

## Limits
Fridges were picked by title. The simulated microphone is kinder to a short window than a real one may be.

## Decision
`keep` the settings as they are: the gains are one or two recordings, and a shorter window reads more of a real
microphone's noise. More tones is the next thing to try if a real run shows fridge tones left over.

## Next Step
The one real test (`python scripts/compare_following.py`).
