# Experiment: main's live mode against the fast, streaming one

## Status
- `done`, 2026-12-26, 17:36 to 17:55 UTC. axel asked for the comparison; the phone left in place.

## Purpose
Whether the fast version (`claude/fast-loop`, `b955854`, not merged) takes more off the recorded hums than main.

## Setup
This Mac at volume 55, the other Mac playing the three hums at volume 60, the phone over Wi-Fi on the fast
version's page. Three runs of each version per hum, order turned round each time, five tones allowed.

## Run Command
```bash
python scripts/benchmark_live.py --player http://axels-MacBook-Pro-for-Steep.local:8766 --main ~/Dev/soundgen \
    --player-volume 60 --volume 55
```

## Results
dB quieter with cancelling on than off: median, then the three runs. Negative is louder.

| Hum | Score | main | fast |
| --- | --- | --- | --- |
| fridge | main tone | 1.0 (1.3, 1.0, -1.2) | 1.2 (-4.1, 1.9, 1.2) |
| fridge | whole, dB(A) | -0.1 | -1.0 (-1.0, -2.6, 0.0) |
| freezer | main tone | 0.5 (9.6, -0.6, 0.5) | 15.5 (15.5, 18.1, 2.0) |
| freezer | whole, dB(A) | 0.2 | 0.5 |
| transformer | main tone | 18.5 (18.5, 6.0, 19.5) | 6.7 (-5.1, 6.7, 6.7) |
| transformer | whole, dB(A) | 0.1 | -2.3 (-0.6, -3.0, -2.3) |

- A sound took 66 to 84 ms from the Mac to the phone and back in the fast runs.
- `runs/benchmark/20261226-173621` in the fast checkout.

## Decision
`tune`

## Conclusion
Neither makes these hums quieter as a whole on these speakers. The fast one is not yet a replacement: better on
the freezer's tone, worse on the transformer's and on its whole sound.

## Next Step
See why the fast version adds sound on the transformer.
