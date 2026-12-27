# Experiment: do the real tests run through from one command? (rehearsal)

## Status
- `done`. Cloud container; no sound played. 2026-12-27, about 10:48 to 11:00 UTC. Written after the runs.

## Purpose
One short sitting for axel: `python scripts/real_tests.py` (delay probe, with and without `--continuous`, JBL join).

## Method
Fake desk with one tone (`tests/test_live_ears.ToneDesk`) for the comparison, a made-up sound card for the delay
probe and a made-up recording for the join check, so that the summary reads what the real scripts print. Step failures
and a missing JBL: `tests/test_real_tests.py`.

## Results
- All three steps ran and were summed up. A failed step did not stop the next.
- Found: a run of the comparison took 2 to 3 minutes, not the 1 to 2 that was said, mostly for three checks and aiming
  again. With one check (`--one-check`) it takes 62 s without and 78 s with `--continuous`.
- Found: the comparison would have said that continuous following never ran, because the session log has no
  "following" entry when the check comes at once. It now reads what the run printed.
- The check goes on following while the anti-tones are on, so it does compare the two ways.

## Limits
One tone on a made-up desk: no dB here says anything about the Macs. Five tones may take somewhat longer to measure.
The join check and the delay probe saw no real sound card.

## Decision
`keep`

## Next Step
The sitting on the Macs, when axel wants it.
