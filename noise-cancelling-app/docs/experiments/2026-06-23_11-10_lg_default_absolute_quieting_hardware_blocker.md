# Current Understanding: LG default absolute quieting blocker

## Snapshot
- Status: `ongoing`
- Last updated: `2026-06-23 11:50 UTC`
- Scope: the LG H870 `default` source, the canonical 180 Hz hold benchmark, and the new absolute source-only quieting target

## What We Know
- The benchmark wrapper and absolute reduction metric are in place.
- The best durable live gate so far is still the replay-selected predictive family with `relock_rounds=1`, `min_confidence_db=3.0`, `min_stability_score=0.25`, and `complex_gain=0.5625`.
- That gate can beat canonical hold reduction, but the latest replay-backed five-round benchmark still reports essentially no absolute source-only improvement.
- An older loose predictive sweep is the strongest saved absolute-quieting family so far.
- In `trial_05_predictive-loose`, round 1 achieved `4.03 dB` source-only reduction and `2.66 dB` better final-hold reduction than canonical.
- That result used `relock_rounds=2`, `predictive_track=true`, `min_confidence_db=0.25`, `lock_amplitude_step=0.0025`, and `lock_phase_step_deg=2.0`.
- The same family was only checked in a two-round benchmark, so durability is still unproven.
- Offline replay now works from the saved summary shape and selects `update clipping` as the best control-law variant on the loose family.
- The replay-selected durability cell is now the summary-backed `raw_window_sec=0.1`, `min_confidence_db=3`, `min_stability_score=0.25`, `complex_gain=0.75` cell.
- The replay-selected controller failed the five-round hardware validation.
- Candidate mean final-hold reduction was `-7.44 dB`, canonical was `-0.20 dB`, and no round was positive versus source-only baseline.
- The strongest saved loose family also failed on current hardware.
- Its five-round mean final-hold reduction was only `0.57 dB`.
- The replay selector was widened to account for source-only reduction, but it still picked the same stale low-confidence cell.
- The current blocker is now controller quality, not device visibility.

## Main Blocker
- The replay-selected loose-family seed does not generalize to the five-round hardware benchmark.
- Without a better replay seed, more hardware validation just repeats the same failure.
- The historical loose family is also too weak in absolute terms to justify another immediate live pass.
- The existing offline search space is not yet wide enough to produce a new durable seed from the saved runs.

## What Looks Most Promising
- Reuse replay-first selection, but keep judging candidates by absolute source-only RMS reduction.
- Promote the replay-selected loose family cell as the next offline seed once hardware is available again.
- Compare that seed against the current durable gate before any new live validation.
- Use the summary-backed replay path as the default offline surrogate for future candidate selection.
- Search for a seed that improves the five-round mean absolute reduction, not just the best single round.
- Focus the next search on better offline candidates, not more repeats of the same loose family.
- Expand the offline search space before any further hardware run if the saved matrix keeps collapsing on low confidence.

## What Not To Do
- Do not treat the canonical-only gain as sufficient proof of real quieting.
- Do not continue live hardware validation until the source output device is restored or the experiment pair is intentionally changed.

## Next Step
- Go back to replay selection and look for a seed with positive five-round mean absolute reduction.
- Keep the summary-backed replay path as the offline selector for future iterations.
- If replay cannot find a better seed, widen the offline search before using the speaker again.
