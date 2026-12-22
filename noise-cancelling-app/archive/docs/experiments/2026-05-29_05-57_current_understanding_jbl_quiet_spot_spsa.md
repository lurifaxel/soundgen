# Current Understanding: JBL quiet-spot SPSA

## Snapshot
- Status: `needs-geometry-change`
- Last updated: `2026-05-29 05:57 UTC`
- Scope: JBL Flip 5 -> MacBook anti-noise -> LG_H870 phone mic quiet-spot experiments around `140 Hz`

## What We Know
- The hardware chain is healthy again: the JBL Flip 5 is visible on macOS, the MacBook speakers are visible, and the phone heartbeat plus mic meter are connected.
- The phone telemetry is live and useful. It reports low-frequency dominant tone, band levels, confidence, clipping, and a crude stability score.
- Calibration-seeded search is materially better than seed-only search.
- A coarse calibration-seeded SPSA run found a best evaluated `140 Hz / 0.06125 / 261.225°` candidate with `3.82 dB` reduction versus local source-only control, but only `2.44 dB` mean reduction over confirmation repeats and `1.84 dB` over the final `2 s` hold.
- A tighter SPSA schedule improved the short proof further, reaching a confirmed `4.01 dB` mean reduction and `4.09 dB` on the final `2 s` hold with candidate `140 Hz / 0.08 / 299.85°`.
- The same tighter schedule did not survive a `10 s` hold: the best candidate during that run was `140 Hz / 0.0764 / 271.77°`, but the final 10-second hold was `-5.99 dB` versus local source-only control.
- The 140 Hz neighborhood remains the right place to search, but exact amplitude/phase are not stable enough yet to claim a durable quiet spot.

## What Seems Non-Viable
- Seed-only replay after geometry changes. Previously good candidates become stale as soon as the Mac, JBL, or phone moves.
- Coarse grid/refinement search as the main path. It can find promising candidates, but it has not produced a durable 10-second proof.
- The first coarse SPSA schedule. It improved the metric but did not survive confirmation or hold long enough to matter.
- Assuming a short proof transfers automatically to a long hold. The `4.09 dB` / `2 s` short proof collapsed when stretched to `10 s`.

## What Still Looks Plausible
- Calibration-seeded SPSA as the refinement layer.
- A more conservative hold-aware controller that keeps the best candidate locked instead of continuing to drift after finding it.
- A geometry or placement change, if the current long-hold instability persists.
- Another low-frequency tone near `140 Hz` or a nearby band, but only after the controller can hold the current one longer.

## Current Constraint
- The controller can find short-lived quiet spots, but the current geometry and hold behavior do not yet support a stable `6 dB for 10 s` reduction.

## Algorithm Overview
- Measure the secondary path, derive a path-aware `140 Hz` seed, then run SPSA-style amplitude/phase perturbations around that seed.
- Interleave each candidate with source-only control, score against phone RMS plus low-frequency telemetry, confirm the best candidate, then hold it.
- The search is better than grid-only, but long-hold stability still falls off.

## Domain Terms
- `dBFS`: digital level relative to full scale, not room loudness.
- `quiet spot`: the point where anti-noise is supposed to reduce the measured sound at the phone mic.
- `secondary path`: how Mac anti-noise reaches the phone mic through the room and hardware.
- `source-only control`: the source tone with anti-noise set to zero, used as the baseline for comparison.
- `SPSA`: a small-step adaptive search that perturbs amplitude and phase and moves based on measured feedback.
- `phone telemetry`: the phone’s low-frequency measurement fields, including dominant tone, band levels, confidence, clipping, and stability.

## Most Useful Next Experiments
- Run a hold-only test centered on the best short-proof candidate and see whether the long-hold failure is due to search drift or the candidate itself.
- Add explicit lock/backoff logic so the controller stops drifting once it finds the best candidate.
- Try a small geometry or placement tweak only if the hold-only check still collapses.

## What To Change
- Make the controller more hold-aware and less willing to keep stepping after it finds a promising candidate.
- Consider fewer or smaller late-stage perturbations after a good candidate is found.
- If the hold-only check still fails, change placement before spending more time on fine tuning.

## What Not To Spend Time On
- Replaying stale candidates from older geometry.
- More coarse grid search on the same setup.
- 80 Hz work on this placement until the 140 Hz path is more stable.

## Evidence Links
- [2026-05-29_05-34_quick_hardware_diagnostic.md](/Users/axel/Dev/soundgen/noise-cancelling-app/docs/experiments/2026-05-29_05-34_quick_hardware_diagnostic.md)
- [2026-05-29_05-44_calibration_seeded_spsa_140hz.md](/Users/axel/Dev/soundgen/noise-cancelling-app/docs/experiments/2026-05-29_05-44_calibration_seeded_spsa_140hz.md)
- [2026-05-29_05-52_calibration_seeded_spsa_refine_140hz.md](/Users/axel/Dev/soundgen/noise-cancelling-app/docs/experiments/2026-05-29_05-52_calibration_seeded_spsa_refine_140hz.md)
- [2026-05-29_05-55_spsa_140hz_long_hold.md](/Users/axel/Dev/soundgen/noise-cancelling-app/docs/experiments/2026-05-29_05-55_spsa_140hz_long_hold.md)

## Notes
- Short-proof success is real, but it is not the same as a durable ANC result.
- The same controller shape can pass `2 s` and fail badly at `10 s`, so stability still matters more than raw best-case reduction.
