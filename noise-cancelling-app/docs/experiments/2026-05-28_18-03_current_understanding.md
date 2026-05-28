# Current Understanding: JBL quiet-spot search

## Snapshot
- Status: `active`
- Last updated: `2026-05-28 18:03 UTC`
- Scope: current understanding of the JBL Flip 5 / MacBook / Android phone quiet-spot work, especially the 140 Hz proof path

## What We Know
- The phone telemetry path now exposes usable low-frequency structure, not just RMS: `low_frequency_estimate`, `low_frequency_telemetry`, top candidates, band magnitudes, clipping, and a stability score.
- The telemetry only appears after the phone server is restarted on the updated code; a stale server can reject the new mic-meter command kinds and hide the new fields.
- Telemetry-guided quiet-spot ranking is better than RMS-only ranking.
- On the current JBL / MacBook / LG_H870 geometry, telemetry-guided search with confirmation fixed reached a real but still small `140 Hz` improvement: about `0.59 dB` for a `10 s` hold.
- The best measured result in the latest runs was `140 Hz / 0.12 / 180 deg` with interleaved local control, but it still fell far short of the `6 dB for 10 s` goal.
- Quiet-spot replay candidates are geometry-specific. Moving the Mac, JBL, or phone can invalidate a previously good `140 Hz / amplitude / phase` tuple.
- Direct script invocation from `scripts/` needs a repo-root `sys.path` bootstrap when importing `src.*`.

## What Seems Non-Viable
- Pure RMS-only ranking for candidate selection.
- Replaying a stale quiet-spot candidate after the devices move.
- Expecting the current geometry to hit the goal by search tuning alone, without calibration or a better seed.

## What Still Looks Plausible
- Secondary-path calibration to seed a better initial `140 Hz` phase/amplitude.
- A telemetry-guided adaptive controller that uses the phone feedback as its optimization signal.
- A calibrated local-control search that compares candidates against a nearby source-only control window.
- Generalizing the method to another low-frequency tone after the `140 Hz` path is stabilized.

## Current Constraint
- The current geometry and source authority are still too weak for a clean `6 dB for 10 s` proof. Telemetry improves the search, but it does not yet produce enough cancellation on its own.

## Algorithm Overview
- Warm the JBL source.
- Collect a source-only baseline.
- Score candidates using the phone mic RMS plus the phone low-frequency telemetry.
- Rank candidates with a `priority_score` that prefers tone reduction and penalizes instability or clipping.
- Optionally interleave a local source-only control window for each candidate.
- Confirm the top candidates with the same telemetry-aware signal.
- Hold the best candidate for the final 10-second check.

## Domain Terms
- `JBL Flip 5`: the Bluetooth tone source played by the Mac.
- `MacBook anti-noise`: the Mac speaker output used as cancellation audio.
- `phone heartbeat`: the JSON status the phone app posts back to the Mac server.
- `low_frequency_estimate`: the phone's dominant low-frequency bin estimate.
- `low_frequency_telemetry`: the richer phone feedback object with top candidates, band magnitudes, clipping, and stability.
- `tone_mag_dbfs`: the measured magnitude of the dominant low-frequency tone in the phone telemetry.
- `priority_score`: the search ranking signal used to choose candidates.
- `interleave_control`: a local source-only control measurement taken right next to each candidate.
- `baseline tone magnitude`: the source-only tone metric used when comparing candidate tone reduction.

## Most Useful Next Experiments
- Secondary-path calibration for the `140 Hz` path.
- Use the calibration result to seed the phase/amplitude search and rerun the quiet-spot proof.
- If the calibrated path still stalls, test whether a small placement or source-level change improves authority enough to matter.

## What To Change
- Add a calibration step that estimates the Mac-to-phone transfer for `140 Hz`.
- Keep the telemetry-guided ranking and confirmation logic.
- Consider making interleaved control the default for the proof path once calibration is in place.

## What Not To Spend Time On
- Stale replay candidates.
- RMS-only ranking.
- More phone GUI reshaping.
- Broad optimization runs that ignore the tone telemetry now available.

## Evidence Links
- [2026-05-28_17-44_phone_telemetry_enhancement_check.md](/Users/axel/Dev/soundgen/noise-cancelling-app/docs/experiments/2026-05-28_17-44_phone_telemetry_enhancement_check.md)
- [2026-05-28_17-52_telemetry_guided_quiet_spot_rerun.md](/Users/axel/Dev/soundgen/noise-cancelling-app/docs/experiments/2026-05-28_17-52_telemetry_guided_quiet_spot_rerun.md)
- [2026-05-28_17-56_telemetry_guided_quiet_spot_confirmation_fixed_rerun.md](/Users/axel/Dev/soundgen/noise-cancelling-app/docs/experiments/2026-05-28_17-56_telemetry_guided_quiet_spot_confirmation_fixed_rerun.md)
- [2026-05-28_17-59_telemetry_guided_quiet_spot_interleaved_control_rerun.md](/Users/axel/Dev/soundgen/noise-cancelling-app/docs/experiments/2026-05-28_17-59_telemetry_guided_quiet_spot_interleaved_control_rerun.md)

## Notes
- The telemetry-guided path is moving in the right direction, but the next real gain likely comes from calibration rather than more ranking tweaks.
