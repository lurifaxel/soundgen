# Experiment: Fixed 140 Hz quiet-spot rerun under current geometry

Filename convention: `YYYY-MM-DD_HH-MM_<readable-slug>.md` in UTC, timestamp first.

## Status
- `failed`

## Purpose
Test whether the current JBL Flip 5 + MacBook Pro Speakers + LG H870 geometry can still find a valid quiet spot when the search is forced to `140 Hz` directly.

## Hypothesis
If the search is pinned to `140 Hz` instead of using the phone estimator's auto-frequency gate, then the script can evaluate anti-noise candidates under the current geometry and either recover a usable reduction or fail with a clear tuning result.

## Control
Keep the same hardware chain, phone server, phone app, and `140 Hz` target as the earlier quiet-spot work.

## Variable
Replace the auto-frequency search with a fixed `140 Hz` search.

## Primary Metric
Whether the fixed `140 Hz` search finds a candidate that improves the phone-mic reduction on the current setup.

## Stop Condition
Stop if the phone path is not ready or the search repeatedly scores worse than control.

## Setup
- Device(s): JBL Flip 5 source output `3`; MacBook Pro Speakers anti-noise output `2`; LG H870 Android phone mic feedback.
- Signal type: `140 Hz` source fixture.
- Control path: phone server on `http://127.0.0.1:8765` with `adb reverse tcp:8765 tcp:8765`.
- Important parameters: fixed `140 Hz` target, `6 dB` threshold, `10 s` required success duration.
- Source settings: JBL device `3`; generated source amplitude `0.16`.
- Anti-noise settings: MacBook Pro Speakers device `2`; Mac system volume should stay at the current usable level.
- Commit hash: current `main` after the geometry-aware replay guard.
- Hardware check: confirm the JBL is connected over Bluetooth, the phone app is on `phone-noise-source`, and the phone heartbeat is live before starting.

## Run Command
Use the quiet-spot search script with `--search-frequencies-hz 140.0`.

## Procedure
1. Inspect the current phone screen and server state.
2. Create or update this note.
3. Verify the actual current hardware chain.
4. Run the fixed `140 Hz` quiet-spot search.
5. Record the resulting run directory and measured reduction.

## Expected Failure Mode
The geometry still does not support enough authority for a stable quiet spot, even when the search is pinned to `140 Hz`.

## Artifacts
- `runs/phone_quiet_spot_search/.../config.json`
- `runs/phone_quiet_spot_search/.../phone_mic_samples.jsonl`
- `runs/phone_quiet_spot_search/.../report.json`

## Results
- The fixed `140 Hz` rerun completed and wrote `runs/phone_quiet_spot_search/20260528-170614_phone_quiet_spot_search/report.json`.
- The candidate sweep found no improvement over source-only control: the confirmed best candidate was `140.0 Hz / 0.03 / 0.0°` with `0.0 dB` reduction for the full `10 s` hold.
- The success gate failed only on the reduction check, with `reduction_db = 0.0` and `success_10db_for_10s = false`.

## Decision
- `repeat`

## Conclusion
- The current geometry does not currently support a meaningful quiet spot even when the search is pinned to `140 Hz`.
- This is a calibration/geometry problem, not a replay problem.

## Next Step
Move toward calibration or placement changes before spending more time on the same search grid.

## Notes
This rerun isolates anti-noise tuning from the phone estimator's auto-frequency gate.
