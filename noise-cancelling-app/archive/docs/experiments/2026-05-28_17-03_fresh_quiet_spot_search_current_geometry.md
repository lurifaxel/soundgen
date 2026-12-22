# Experiment: Fresh quiet-spot search under current geometry

Filename convention: `YYYY-MM-DD_HH-MM_<readable-slug>.md` in UTC, timestamp first.

## Status
- `failed`

## Purpose
Find out whether the current JBL Flip 5 + MacBook Pro Speakers + LG H870 placement can produce a new valid quiet spot after the setup moved.

## Hypothesis
If we rerun the quiet-spot search from the GUI on the current geometry, then the search will either find a new candidate that improves the phone-mic reduction or fail clearly enough to show that the old candidate no longer applies.

## Control
Keep the same hardware chain, phone server, phone app, and `140 Hz` target as the earlier quiet-spot work.

## Variable
Run a fresh quiet-spot search instead of replaying the saved winner from the older geometry.

## Primary Metric
Whether the fresh search finds a candidate that meets or improves on the `6 dB for 10 s` threshold on the current setup.

## Stop Condition
Stop if the phone path is not ready, the JBL/Mac device chain is not selected, or the search repeatedly scores worse than control.

## Setup
- Device(s): JBL Flip 5 source output `3`; MacBook Pro Speakers anti-noise output `2`; LG H870 Android phone mic feedback.
- Signal type: `140 Hz` source fixture.
- Control path: phone server on `http://127.0.0.1:8765` with `adb reverse tcp:8765 tcp:8765`.
- Important parameters: `140 Hz` target, `6 dB` threshold, `10 s` required success duration, fresh search path.
- Source settings: JBL device `3`; generated source amplitude `0.16`.
- Anti-noise settings: MacBook Pro Speakers device `2`; Mac system volume should stay at the current usable level.
- Commit hash: current `main` after the geometry-aware replay guard.
- Hardware check: confirm the JBL is connected over Bluetooth, the phone app is on `phone-noise-source`, and the phone heartbeat is live before starting.

## Run Command
Use the GUI quiet-spot demo fresh-search path, not the replay path.

## Procedure
1. Inspect the current phone screen and server state.
2. Create or update this note.
3. Verify the actual current hardware chain.
4. Run the fresh quiet-spot search from the GUI.
5. Record the resulting run directory and measured reduction.

## Expected Failure Mode
The stale saved candidate no longer applies and the fresh search either fails to find a better one or shows the setup lacks enough authority under the current geometry.

## Artifacts
- `runs/phone_quiet_spot_search/.../config.json`
- `runs/phone_quiet_spot_search/.../phone_mic_samples.jsonl`
- `runs/phone_quiet_spot_search/.../report.json`

## Results
- The first fresh-search attempt with `search_frequencies_hz=auto` failed before scoring candidates because the phone low-frequency estimator only reported `100 Hz` at `0.20 dB` confidence after warmup, which is below the script's `6.00 dB` gate.

## Decision
- `repeat`

## Conclusion
- The current geometry is not yet giving the search script enough frequency-confidence to use the auto-frequency path safely.

## Next Step
Rerun the search with an explicit `140 Hz` target so the experiment tests anti-noise tuning separately from the phone estimator's auto-frequency gate.

## Notes
This is a geometry-sensitive rerun, not a replay of the earlier winner.
