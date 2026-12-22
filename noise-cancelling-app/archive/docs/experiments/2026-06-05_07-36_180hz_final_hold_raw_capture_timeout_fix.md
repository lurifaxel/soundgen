# Experiment: 180 Hz final-hold raw-capture timeout fix

## Status
- `done`
- Start time: 2026-06-05:07-36-00
- End time: 2026-06-05:07-40-00

## Purpose
Make the final-hold raw-audio artifact wait long enough that the uploaded WAV and metadata are complete before the report is written.

## Hypothesis
If the final-hold raw-capture wait is longer and bounded separately from the search captures, then the report will include complete raw WAV artifacts for the control and candidate hold windows instead of racing ahead of the upload.

## Control
The previous tracker-gate and fixed-hold runs, where the final-hold raw capture sometimes remained incomplete in the report.

## Variable
Increase the final-hold raw-capture wait timeout while leaving the candidate search and replay logic unchanged.

## Primary Metric
Whether the final-hold report contains complete raw-audio capture artifacts for both control and candidate windows.

## Stop Condition
Stop when the final-hold raw captures are complete in the report, or when the longer wait still fails and we can document a better failure reason.

## Setup
- Device(s): JBL Flip 5 source, MacBook Pro Speakers anti-noise, phone mic as measurement point
- Signal type: `180 Hz` tone
- Control path: `scripts/run_phone_quiet_spot_search.py`
- Important parameters: `--source-frequency-hz 180`, `--initial-anti-frequency-hz 180`, `--source-amplitude 0.04`, `--skip-source-calibration`, `--search-frequencies-hz 180`, `--seed-frequency-hz 180`, `--seed-amplitude 0.004167`, `--seed-phase-deg 28.247771`, `--search-amplitudes 0.004167`, `--search-phases-deg 28.247771`, `--score-raw-capture`, `--confirmation-candidates 1`, `--confirmation-repeats 5`, `--confirmation-score-sec 1`, `--final-hold-sec 10`, `--final-hold-segment-sec 10`, `--final-hold-relock-rounds 0`, `--final-hold-predictive-track`, `--final-hold-predictive-min-confidence-db 4.5`, `--final-hold-raw-capture`
- Source settings: JBL Flip 5, generated source level `0.04`
- Anti-noise settings: MacBook Pro Speakers, Mac system volume `100`
- Commit hash: current branch state before the timeout-fix rerun
- Hardware check: verify the prepared phone/Mac testbed is healthy before the rerun

## Setup Command
`./.venv/bin/python scripts/prepare_phone_testbed.py`

## Run Command
`./.venv/bin/python scripts/run_phone_quiet_spot_search.py --source-output-device "JBL Flip 5" --anti-output-device "MacBook Pro Speakers" --source-frequency-hz 180 --initial-anti-frequency-hz 180 --source-amplitude 0.04 --skip-source-calibration --search-frequencies-hz 180 --seed-frequency-hz 180 --seed-amplitude 0.004167 --seed-phase-deg 28.247771 --search-amplitudes 0.004167 --search-phases-deg 28.247771 --score-raw-capture --secondary-path-ir runs/mac_tone_benchmark/round_03/probe/20260602-084721/secondary_path_ir.npy --secondary-path-report runs/mac_tone_benchmark/round_03/probe/20260602-084721/secondary_path_report.json --confirmation-candidates 1 --confirmation-repeats 5 --confirmation-score-sec 1 --final-hold-sec 10 --final-hold-segment-sec 10 --final-hold-relock-rounds 0 --final-hold-predictive-track --final-hold-predictive-min-confidence-db 4.5 --final-hold-raw-capture`

## Procedure
1. Inspect the target UI/device state.
2. Update the harness timeout so final-hold raw capture does not race the upload.
3. Verify the actual hardware in use, and do not assume a device chain from memory or prior runs.
4. Run the smallest meaningful rerun.
5. Check that the raw WAV artifacts are complete before interpreting the hold result.

## Expected Failure Mode
The longer wait still fails to produce complete raw-capture artifacts, which would mean the capture lifecycle itself needs work rather than just a longer timeout.

## Artifacts
- `runs/phone_quiet_spot_search/.../report.json`
- `runs/phone_quiet_spot_search/.../phone_mic_samples.jsonl`
- `runs/phone_sine_null_sweep/.../phone_raw_audio/*.wav`

## Results
- The longer final-hold raw-capture wait worked: both the control and candidate hold windows uploaded complete WAV and JSON artifacts.
- The final predictive hold still failed badly, so the timeout fix solved artifact completeness but not controller stability.
- The rerun's final predictive hold finished at `reduction_db = -28.073146447432297` and `tone_reduction_db = -30.014695814520557`.
- The hold tracker updated 13 times and then froze under `low_confidence` 26 times, which is useful evidence for the next controller tuning step.

## Decision
- `promote`

## Conclusion
This fix made the final-hold evidence complete enough to trust. The remaining blocker is the controller, not the artifact plumbing.

## Next Step
Use the complete-artifact rerun as the baseline for the next controller tuning step, likely around tracker aggressiveness or authority balance.
