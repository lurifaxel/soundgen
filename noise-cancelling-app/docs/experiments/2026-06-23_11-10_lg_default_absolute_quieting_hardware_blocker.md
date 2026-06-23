# Current Understanding: LG default absolute quieting blocker

## Snapshot
- Status: `ongoing`
- Last updated: `2026-06-23 11:27 UTC`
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
- That replay path is no longer the blocker.
- The current live run could not start because `JBL Flip 5` is not present in the Mac output-device list.
- The visible output devices are currently `MacBook Pro Speakers`, `BlackHole 2ch`, `Microsoft Teams Audio`, `NoMachine Audio Adapter`, and `NoMachine Microphone Adapter`.

## Main Blocker
- The intended LG source output device is still missing from the Mac output-device list.
- Without that source path, the absolute quieting benchmark cannot be rerun faithfully.

## What Looks Most Promising
- Reuse replay-first selection, but keep judging candidates by absolute source-only RMS reduction.
- Promote the replay-selected loose family cell as the next offline seed once hardware is available again.
- Compare that seed against the current durable gate before any new live validation.
- Use the summary-backed replay path as the default offline surrogate for future candidate selection.

## What Not To Do
- Do not treat the canonical-only gain as sufficient proof of real quieting.
- Do not continue live hardware validation until the source output device is restored or the experiment pair is intentionally changed.

## Next Step
- Restore the intended source device and rerun the five-round absolute quieting benchmark.
- Start from the replay-selected loose family cell rather than the current near-zero absolute gate.
- Keep the summary-backed replay path as the offline selector for future iterations.
