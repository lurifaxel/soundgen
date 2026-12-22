# Current Understanding: 180 Hz quiet source and authority balance

## Snapshot
- Status: `active`
- Last updated: `2026-06-05 06:51 UTC`
- Scope: the current `180 Hz` calibrated quiet-spot flow for the JBL Flip 5 / MacBook Pro Speakers / phone-mic geometry

## What We Know
- The raw-audio path is trustworthy enough to diagnose controller behavior, and the final-hold reports point at the actual uploaded WAVs under the phone server run directory.
- The quieter `180 Hz` source level `0.04` is still visible at the phone mic and is a valid diagnostic floor.
- The authority refresh at `0.04` showed a strong anti-to-source relationship, so the quieter source level is not obviously too weak for calibration work.
- The live quiet-source validation at `0.04` still failed badly. The final hold drifted to `reduction_db = -22.90323150176898` and `tone_reduction_db = -26.34386467383301`.
- The software-selected quiet-source candidate also failed live. It improved the candidate selection story on paper, but the final hold still drifted to `reduction_db = -24.677365813386054` and `tone_reduction_db = -25.898276229609365`.
- The final hold also ended worse than the source-only control on the raw tone metric, so source reduction alone did not make the controller stable.
- The predictive tracker still updated and then fell back under `low_confidence`, which means the live control law is still not holding the null in this geometry even when seeded from the software-selected quiet-source candidate.
- `180 Hz` remains the best current candidate tone, but the stable hold problem is still the main blocker.
- Short-window raw-audio scoring and replay remain the right ways to inspect controller behavior; the noisy part is the live authority/stability, not the analysis path.

## What Seems Non-Viable
- Treating source reduction by itself as the answer. `0.04` is a useful quieter floor, but it does not rescue the live hold.
- Expecting the software-selected direct anti-tone seed by itself to rescue the live hold. The candidate changes, but the hold still collapses.
- Expecting the current predictive tracker to stabilize the null just because the source is quieter.
- Moving on to broader sweeps before the controller/authority balance is understood better.

## What Still Looks Plausible
- Using `0.04` as the quiet diagnostic floor for future authority checks or estimator experiments.
- Keeping `180 Hz` as the proof tone for this geometry.
- Improving the estimator or feedback signal rather than lowering the source further.
- Using the raw-audio metric to compare live behavior against replayed controller candidates.
- Treating the quiet-source software-calibrated candidate as evidence that the estimator is sensitive to the source capture, even though it still does not solve the live hold.

## Current Constraint
- The main problem is still controller stability and authority balance. The source can now be made quieter without losing visibility, but the controller still cannot keep the null centered.

## Algorithm Overview
- Use a bounded secondary-path estimate to seed an `180 Hz` anti-tone.
- Confirm the best candidate in a short window.
- Hand the candidate to a bounded predictive tracker with complex-step updates.
- Score the final hold from raw phone audio and compare it against the source-only control.

## Domain Terms
- `180 Hz`: the current proof tone for this geometry.
- `raw-audio score`: the tone metric derived from uploaded WAVs from the phone mic.
- `authority`: how strongly the Mac anti-noise path can move the phone-mic tone relative to the source.
- `quiet floor`: the quietest source level that is still visible enough to support diagnostics.
- `complex-step`: a bounded update rule that adjusts the anti-tone using a complex tone error.
- `final hold`: the longer test window used to see whether the candidate stays effective.

## Most Useful Next Experiments
- Revisit the estimator or feedback signal using the quieter `0.04` floor as a diagnostic input.
- Check whether a different secondary-path estimate or a stronger authority seed can keep the hold closer to the short confirmation result.
- If the predictor still collapses, compare the live raw-audio metric directly against replay before trying broader sweeps.

## What To Change
- Keep the source quiet enough to avoid unnecessary loudness, but do not assume a quieter source fixes the hold.
- Prefer small tracker-step changes over new sweep families.
- Treat faint anti-tone as a real authority failure mode before blaming the controller.
- If the tracker repeatedly freezes under low confidence, inspect the seed and authority estimate before trying more hold tweaks.
- Prefer quieter candidates on selection ties; loud tie-breaks are a bad default here.

## What Not To Spend Time On
- More broad sweeps on `140 Hz`.
- Phone-side volume tuning.
- Exact inverse seeds in the tiny-amplitude range.
- Repeated fixed holds without a confidence-aware tracker.

## Evidence Links
- [Quiet source validation](/Users/axel/Dev/soundgen/noise-cancelling-app/docs/experiments/2026-06-05_06-49_180hz_quiet_source_validation.md)
- [Quiet source authority refresh](/Users/axel/Dev/soundgen/noise-cancelling-app/docs/experiments/2026-06-05_06-46_180hz_quiet_source_authority_refresh.md)
- [Source visibility sweep](/Users/axel/Dev/soundgen/noise-cancelling-app/docs/experiments/2026-06-05_06-44_180hz_source_visibility_sweep.md)
- [Seeded validation note](/Users/axel/Dev/soundgen/noise-cancelling-app/docs/experiments/2026-06-05_06-24_180hz_predictive_seeded_validation.md)
- [Normalized complex-step validation](/Users/axel/Dev/soundgen/noise-cancelling-app/docs/experiments/2026-06-05_06-31_180hz_normalized_complex_step_validation.md)
- [Quieter tie-break validation](/Users/axel/Dev/soundgen/noise-cancelling-app/docs/experiments/2026-06-05_06-39_180hz_quieter_tie_break_validation.md)
- [Secondary-path calibration search](/Users/axel/Dev/soundgen/noise-cancelling-app/docs/experiments/2026-06-05_06-11_180hz_secondary_path_calibration_search.md)
- [Raw-audio understanding](/Users/axel/Dev/soundgen/noise-cancelling-app/docs/experiments/2026-06-04_17-22_180hz_raw_audio_understanding.md)

## Notes
- The quieter source level is useful as a diagnostic floor, but it is not a cure for the live hold.
- The next algorithm win probably comes from a better estimator / feedback signal or a better authority seed, not from lowering the source further.
