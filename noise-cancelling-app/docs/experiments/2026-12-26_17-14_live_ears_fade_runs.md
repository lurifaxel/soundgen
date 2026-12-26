# Experiment: ear mode's fade, old and new following

Written afterwards.

## Status
- `done`, cut short: axel needed the phone at 17:30 UTC. 2026-12-26, 17:14 to 17:30, unattended.

## Purpose
How much the fade varies between runs at 100 Hz, what 200 Hz gives, and whether following as the hold test does
(PR 187) keeps more.

## Method
```bash
python scripts/live_cancel.py --ears --unattended 180 --volume 55 --max-tones 1
```
The other Mac playing at volume 60. Old following: commit `a486976`. New: `4d70e94`.

## Results
dB quieter at the phone's one spot.

| Following | Tone | At 10 s | At 180 s | Aimed again | Note |
| --- | --- | --- | --- | --- | --- |
| old | 100 Hz | 17.8 | 14.1 | 10.1 | |
| old | 200 Hz | 7.2 | 6.9 | 7.8 | |
| new | 100 Hz | 14.9 | 1.2 | 0.3 | one stall; rounds 25 dB apart |
| new | 100 Hz | none | none | none | calibration failed: left ear readings unsteady, 121% unexplained |

- All ended by themselves (PR 186). The 200 Hz run of the new following was cut short during setup.
- Earlier the same evening, old following at 100 Hz: 20.2, 11.9, 14.0.

## Decision
`repeat`

## Conclusion
The old following loses 4 to 8 dB over three minutes at 100 Hz and nothing at 200 Hz. The new one is not judged:
one disturbed run and one that never started.

## Next Step
New and `--adaptive` in turn at 100 Hz, when the phone is back.
