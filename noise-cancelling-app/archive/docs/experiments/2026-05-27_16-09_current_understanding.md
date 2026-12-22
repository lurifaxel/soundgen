# Current Understanding: quiet-spot ANC viability

## Snapshot
- Status: `paused`
- Last updated: `2026-05-27 19:00 UTC`
- Scope: Whether the current JBL Flip 5, MacBook speaker, Android phone, and placement can reach the `10 dB for 10 s` quiet-spot target for `80 Hz`, `140 Hz`, and `200 Hz`.

## What We Know
- The Android phone mic feedback path is real and usable. The phone heartbeat reports stable `rms_dbfs`, `peak_dbfs`, and a low-frequency estimate.
- The quiet-spot harness now has the right scaffolding: interleaved local controls, adaptive refinement, 10-second validation, and a suite wrapper for `80`, `140`, and `200 Hz`.
- The MacBook speaker can clearly win at the phone mic for some frequencies in the current geometry, but not uniformly.
- The JBL source can be visible at the phone in some runs, but source visibility is not stable across sessions unless the source setup is carefully controlled.
- The phone mic measurements are dBFS, so the useful metric is delta versus a nearby control, not absolute loudness.

## What Seems Non-Viable
- The exact current geometry is not viable for the full target. The authority check showed MacBook-only at `80 Hz` was about `14.5 dB` below JBL-only at the phone mic, which is too much deficit for a stable `10 dB` cancellation target.
- Spending more time on the exact `80 Hz` geometry without changing placement is not worthwhile. Interleaved searches produced only about `0.15 dB` best local reduction in the current placement.
- Source-weak runs are not useful. When the generated JBL level was too low, the phone estimate drifted onto room noise and correctly aborted the search.
- One-off transient improvements are not trustworthy. A reduced-JBL run briefly showed a candidate, but the 10-second hold collapsed back to a small effect.

## What Still Looks Plausible
- A better physical arrangement could make the target realistic, especially if the MacBook speaker has closer authority at the phone mic and the JBL source is stable enough to remain visible.
- Lowering JBL source volume is plausible if it makes the geometry more workable, but only if the source remains visible and repeatable at the phone.
- A different anti-noise source or closer placement of the anti-noise speaker could still make the quiet spot viable.
- The harness itself is worth keeping. The adaptive search, local controls, and 10-second success gate are all aligned with the goal.

## Current Constraint
- The current hardware geometry is the blocker, not the lack of an optimizer.
- The 80 Hz authority gap is the strongest evidence of that constraint, and the source visibility sweeps show the JBL path is not stable enough in the current live setup.

## Most Useful Next Experiments
- Re-run the source-authority check after any physical placement change, ideally with the phone closer to the quiet spot and the anti-noise source closer to the phone.
- If the JBL volume can be changed, sweep it again only after the source becomes visible and stable at the phone.
- If the geometry is changed, rerun the full `80,140,200 Hz` suite with the existing suite wrapper.

## What To Change
- Change placement before changing the optimizer again.
- If the JBL source volume is adjusted, record the exact JBL setting in the next experiment note.
- Keep the current harness and success gate.

## What Not To Spend Time On
- More adaptive-search iterations on the current exact geometry.
- More tuning around the `80 Hz` source without first restoring stable source visibility.
- Claiming progress from short-lived, single-window improvements.

## Evidence Links
- [Phone source authority max volume](/Users/axel/Dev/soundgen/noise-cancelling-app/docs/experiments/2026-05-27_11-06_phone_source_authority_max_volume.md)
- [JBL source visibility sweep](/Users/axel/Dev/soundgen/noise-cancelling-app/docs/experiments/2026-05-27_12-56_jbl_source_visibility_sweep.md)
- [Confirmed JBL 0.06 80 Hz](/Users/axel/Dev/soundgen/noise-cancelling-app/docs/experiments/2026-05-27_12-52_confirmed_jbl_0_06_80hz.md)
- [Confirmed reduced JBL 80 Hz](/Users/axel/Dev/soundgen/noise-cancelling-app/docs/experiments/2026-05-27_12-43_confirmed_reduced_jbl_80hz.md)
- [Phone quiet spot 80 Hz interleaved](/Users/axel/Dev/soundgen/noise-cancelling-app/docs/experiments/2026-05-27_06-44_phone_quiet_spot_80hz_interleaved.md)
- [Phone quiet spot 80 Hz warm baseline](/Users/axel/Dev/soundgen/noise-cancelling-app/docs/experiments/2026-05-27_06-40_phone_quiet_spot_80hz_warm_baseline.md)
- [Phone quiet spot 80 Hz first search](/Users/axel/Dev/soundgen/noise-cancelling-app/docs/experiments/2026-05-27_06-37_phone_quiet_spot_80hz_first_search.md)
- [Phone source authority max volume](/Users/axel/Dev/soundgen/noise-cancelling-app/docs/experiments/2026-05-27_11-06_phone_source_authority_max_volume.md)

## Notes
- This summary is not a claim that cancellation is impossible in general. It says the current hardware/placement chain is not yet good enough for the required proof target.
- The source-authority and source-visibility checks are the decisive evidence for the pause.
