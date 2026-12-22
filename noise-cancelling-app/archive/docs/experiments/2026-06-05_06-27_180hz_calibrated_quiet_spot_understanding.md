# Current Understanding: 180 Hz calibrated quiet-spot flow

## Snapshot
- Status: `active`
- Last updated: `2026-06-05 06:27 UTC`
- Scope: the current `180 Hz` calibrated quiet-spot flow for the JBL Flip 5 / MacBook Pro Speakers / phone-mic geometry

## What We Know
- The raw-audio path is now trustworthy enough to diagnose controller behavior. Final-hold reports point at the actual uploaded WAVs under the phone server run directory.
- The current quiet default remains `--source-amplitude 0.06` for the JBL source, with Mac system output volume set to `100`.
- There is no phone-side media-volume control in this measurement-only quiet-spot flow, so "phone volume" is not a real tuning knob here.
- `180 Hz` is still the best current candidate tone in this geometry.
- The path-aware seed derived from the secondary-path calibration can produce a promising short confirmation around `0.045 @ 354.15 deg`.
- That same seeded candidate still collapses in the final predictive hold: the latest seeded predictive run reached `reduction_db = -34.24310414365577` and `tone_reduction_db = -36.75995121286335`.
- The predictive tracker did run, but it froze under `low_confidence` after `update_count = 10`, so the control law is moving without stabilizing the candidate.
- Promoting the replay-winning normalized complex-step update into the live tracker did not fix the live hold. On the fully pinned `180 Hz` rerun, the final hold still worsened badly to `reduction_db = -35.03462635813702` and `tone_reduction_db = -37.72237092081192`.
- The live normalized run only managed `update_count = 4` with `fallback_count = 16`, which means the tracker still lacks a reliable feedback signal or authority balance.
- Preferring the quieter candidate on ties improved the live hold compared with the louder tie-break, but it still did not reach a positive reduction. On the quieter-tie rerun, the final hold was `reduction_db = -23.31108656961764` and `tone_reduction_db = -26.707761315311373`.
- The quieter-tie rerun showed the selection fix mattered: the confirmed candidate started at `0.008014 @ 335.773646 deg` instead of jumping to `0.09`, but the hold still drifted and lost the quiet spot.

## What Seems Non-Viable
- Exact inverse anti-tone seeds in the tiny-amplitude range. They are bounded and finite, but too faint to hold.
- Fixed holds without a tracker. The calibrated candidate can look good in confirmation and still collapse during a `5 s` hold.
- Broad sweep-first search as the main answer. Search can find a promising pocket, but it does not solve hold stability.
- `140 Hz` as the primary path for this geometry. It has been useful historically, but the current evidence favors `180 Hz`.
- Phone-side media-volume tuning. That knob is not part of this flow.
- The normalized live tracker by itself. It improved the code path to match replay, but it still failed to stabilize the live `180 Hz` hold.
- The louder tie-break in score ties. It is now known to be the wrong default for this geometry.

## What Still Looks Plausible
- A tighter `180 Hz` predictor around the confirmed `0.045 @ 354.15 deg` neighborhood.
- Secondary-path refinements or authority adjustments that give the tracker a stronger live starting point.
- Candidate-selection rules that keep the final hold on the quieter tie when the short scores are tied.
- Shorter-window raw-audio scoring as the basis for controller iteration, not heartbeat telemetry.
- Better confidence handling only if it is tied to a stronger signal, not just a different threshold.

## Current Constraint
- The main problem is still controller stability and authority balance. The tracker sees the error, but it does not keep the candidate near the useful pocket long enough.

## Algorithm Overview
- Use a bounded secondary-path estimate to seed a `180 Hz` anti-tone.
- Confirm the best candidate in a short window.
- Hand the candidate to a bounded predictive tracker with complex-step updates.
- Score the final hold from raw phone audio and compare it against the source-only control.

## Domain Terms
- `180 Hz`: the current proof tone for this geometry.
- `raw-audio score`: the tone metric derived from uploaded WAVs from the phone mic.
- `path-aware seed`: an anti-tone candidate computed from the estimated Mac-to-phone secondary path.
- `complex-step`: a bounded update rule that adjusts the anti-tone using a complex tone error.
- `confirmation`: a short check that the candidate is promising before the longer hold.
- `final hold`: the longer test window used to see whether the candidate stays effective.

## Most Useful Next Experiments
- Tighten the `180 Hz` predictor around the confirmed `0.045 @ 354.15 deg` candidate and see whether a smaller complex-step can prevent the low-confidence freeze.
- Test whether a slightly different seed neighborhood keeps the final hold closer to the short confirmation result.
- If the predictor still collapses, revisit the secondary-path estimate or the authority balance before broadening the search again.

## What To Change
- Keep the source at `0.06` and the Mac volume at `100` unless a new experiment explicitly says otherwise.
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
- [Seeded validation note](/Users/axel/Dev/soundgen/noise-cancelling-app/docs/experiments/2026-06-05_06-24_180hz_predictive_seeded_validation.md)
- [Normalized complex-step validation](/Users/axel/Dev/soundgen/noise-cancelling-app/docs/experiments/2026-06-05_06-31_180hz_normalized_complex_step_validation.md)
- [Quieter tie-break validation](/Users/axel/Dev/soundgen/noise-cancelling-app/docs/experiments/2026-06-05_06-39_180hz_quieter_tie_break_validation.md)
- [Secondary-path calibration search](/Users/axel/Dev/soundgen/noise-cancelling-app/docs/experiments/2026-06-05_06-11_180hz_secondary_path_calibration_search.md)
- [Raw-audio understanding](/Users/axel/Dev/soundgen/noise-cancelling-app/docs/experiments/2026-06-04_17-22_180hz_raw_audio_understanding.md)

## Notes
- The promising short confirmation is not enough on its own; the hold still needs either a better predictor or better authority balance.
- The latest seeded predictive run is the clearest evidence that the controller moves but does not stabilize yet.
