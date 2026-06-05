# Experiment: 180 Hz quiet-source estimator search

## Status
- `done`
- Start time: 2026-06-05:06-53-00
- End time: 2026-06-05:06-54-20

Approximate time spent on different stages in the experiment, e.g. diagnostics, waiting for phone GUI, etc. as seen in session transcripts.

- prep and note setup: 0 min

## Purpose
Use software-only iteration on the newly captured quiet-source `180 Hz` control WAV to see whether the secondary-path estimator or direct anti-tone candidate changes when the source floor is lowered to `0.04`.

## Hypothesis
If the quieter source-control capture is used as the source reference, then the estimator ranking and direct anti-tone candidate may shift enough to improve the predicted residual, because the source is less dominant and the captured control window should be cleaner.

## Control
The earlier `180 Hz` secondary-path calibration search and its best estimator / anti-tone candidate from the louder `0.06` source floor.

## Variable
Re-run the secondary-path estimator ranking against the quiet-source `0.04` control capture while keeping the same Mac probe report and the same software-only scoring logic.

## Primary Metric
Ranked estimator report quality, especially the best estimator's residual error and predicted anti-tone reduction relative to the source-control WAV.

## Stop Condition
Stop when the software-only estimator search either produces a better bounded candidate than the previous calibration, or clearly shows that lowering the source floor did not improve the estimator / anti-tone choice.

## Setup
- Device(s): software-only analysis using recorded JBL source-control WAVs and the existing Mac probe report
- Signal type: `180 Hz` tone
- Control path: `scripts/run_phone_secondary_path_calibration.py`
- Important parameters: `--frequency-hz 180`, `--window-sec 0.2`
- Source settings: source-control WAV from the quiet-source `0.04` validation run
- Anti-noise settings: none during the software-only search; the anti-tone is computed from recorded artifacts only
- Commit hash: current branch state before the calibration rerun
- Hardware check: no live hardware required for this step; use the recorded artifacts only

## Setup Command
None. This is a software-only rerun over recorded artifacts.

## Run Command
`./.venv/bin/python scripts/run_phone_secondary_path_calibration.py --probe-report runs/mac_tone_benchmark/round_03/probe/20260602-084721/secondary_path_report.json --source-report runs/phone_quiet_spot_search/20260605-064952_phone_quiet_spot_search/report.json --frequency-hz 180 --window-sec 0.2`

## Procedure
1. Inspect the target artifact paths.
2. Create or update this note.
3. Verify the recorded source-control WAV and probe report are the expected ones.
4. Run the software-only estimator comparison.
5. Repeat only if the result is surprising or borderline.

## Expected Failure Mode
The quiet-source control capture is not materially better than the earlier source-control artifact, and the estimator ranking stays the same or the predicted anti-tone remains too weak to matter.

## Artifacts
- `runs/phone_quiet_spot_search/20260605-064952_phone_quiet_spot_search/secondary_path_calibration/report.json`

## Results
- Best estimator: `hann_taper_fft`
- Residual error vs reference: `-30.8189518107919 dB`
- Direct anti-tone candidate: amplitude `0.002129448323014388`, phase `119.01762406676411 deg`
- The best estimator stayed the same as the earlier calibration search, but the quiet-source control WAV produced a different anti candidate than the louder source-control capture.
- The direct anti-tone candidate is finite and bounded, but it is much smaller than the live hold candidates we have been using.

## Decision
- `promote`

## Conclusion
The quieter source floor did not change the best estimator, but it did change the software-derived anti candidate. The estimator choice looks saturated, but the direct anti-tone seed is still sensitive to the source-control capture.

## Next Step
Use the quiet-source direct anti-tone candidate as the next validation seed and check whether a short live hold improves relative to the earlier live runs.

## Notes
- The source-only control capture from the quiet validation is the new thing we want to test.
- Keep the analysis software-only; do not rerun hardware unless the estimator output is surprising enough to justify it.
