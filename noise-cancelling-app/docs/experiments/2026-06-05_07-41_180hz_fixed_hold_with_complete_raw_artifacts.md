# Experiment: 180 Hz fixed hold with complete raw artifacts

## Status
- `done`
- Start time: 2026-06-05:07-41-00
- End time: 2026-06-05:07-50-00

## Purpose
Measure the repeatable `180 Hz` candidate without predictive tracking, using the longer final-hold raw-capture wait so the report contains complete WAV artifacts for both control and candidate windows.

## Hypothesis
If the candidate is held fixed and the raw-capture wait is long enough, then the report should show a cleaner fixed-hold comparison than the predictive tracker run, because the tracker was previously dragging the candidate away and the raw artifacts were sometimes incomplete.

## Control
The just-completed predictive run with the same `180 Hz` geometry and the same raw-scored search path.

## Variable
Disable predictive tracking during the final hold and interleave source-only control against the same candidate, while using the longer 90-second final-hold raw-capture wait.

## Primary Metric
Raw `180 Hz` tone reduction at the phone mic during the final `10 s` hold.

## Stop Condition
Stop when the fixed hold either beats the predictive run or clearly fails the same way, so we know whether the remaining problem is tracker drag or candidate/authority quality.

## Setup
- Device(s): JBL Flip 5 source, MacBook Pro Speakers anti-noise, phone mic as measurement point
- Signal type: `180 Hz` tone
- Control path: `scripts/run_phone_quiet_spot_search.py`
- Important parameters: `--source-frequency-hz 180`, `--initial-anti-frequency-hz 180`, `--source-amplitude 0.04`, `--skip-source-calibration`, `--search-frequencies-hz 180`, `--seed-frequency-hz 180`, `--seed-amplitude 0.004167`, `--seed-phase-deg 28.247771`, `--search-amplitudes 0.004167`, `--search-phases-deg 28.247771`, `--score-raw-capture`, `--confirmation-candidates 1`, `--confirmation-repeats 5`, `--confirmation-score-sec 1`, `--final-hold-sec 10`, `--final-hold-segment-sec 10`, `--final-hold-relock-rounds 0`, `--interleave-control`, `--final-hold-raw-capture`
- Source settings: JBL Flip 5, generated source level `0.04`
- Anti-noise settings: MacBook Pro Speakers, Mac system volume `100`
- Commit hash: current branch state before the fixed-hold rerun
- Hardware check: verify the prepared phone/Mac testbed is healthy before the rerun

## Setup Command
`./.venv/bin/python scripts/prepare_phone_testbed.py`

## Run Command
`./.venv/bin/python scripts/run_phone_quiet_spot_search.py --source-output-device "JBL Flip 5" --anti-output-device "MacBook Pro Speakers" --source-frequency-hz 180 --initial-anti-frequency-hz 180 --source-amplitude 0.04 --skip-source-calibration --search-frequencies-hz 180 --seed-frequency-hz 180 --seed-amplitude 0.004167 --seed-phase-deg 28.247771 --search-amplitudes 0.004167 --search-phases-deg 28.247771 --score-raw-capture --secondary-path-ir runs/mac_tone_benchmark/round_03/probe/20260602-084721/secondary_path_ir.npy --secondary-path-report runs/mac_tone_benchmark/round_03/probe/20260602-084721/secondary_path_report.json --confirmation-candidates 1 --confirmation-repeats 5 --confirmation-score-sec 1 --final-hold-sec 10 --final-hold-segment-sec 10 --final-hold-relock-rounds 0 --interleave-control --final-hold-raw-capture`

## Procedure
1. Inspect the target UI/device state.
2. Create or update this note.
3. Verify the actual hardware in use, and do not assume a device chain from memory or prior runs.
4. Run the smallest meaningful rerun.
5. Check that the raw WAV artifacts are complete before interpreting the hold result.

## Expected Failure Mode
The fixed hold still fails to produce a stable quiet spot, which would mean the candidate or authority balance still needs work even without predictive tracking.

## Artifacts
- `runs/phone_quiet_spot_search/.../report.json`
- `runs/phone_quiet_spot_search/.../phone_mic_samples.jsonl`
- `runs/phone_sine_null_sweep/.../phone_raw_audio/*.wav`

## Results
- The fixed-hold comparison still produced a strong telemetry result without predictive tracking.
- The final success gate passed on telemetry with `reduction_db = 29.603415856349002` and `tone_reduction_db = 29.603415856349002`.
- The raw-capture lifecycle still did not finish cleanly for the final control and candidate windows, even with the longer wait.
- The report therefore still points at incomplete raw WAV artifacts for the final hold, so this run is not yet a fully trustworthy raw-audio comparison.

## Decision
- `tune`

## Conclusion
The candidate itself is strong without predictive tracking, but the interleaved raw-capture path still needs work before the final hold can be trusted as a raw-audio comparison.

## Next Step
Split the final-hold raw captures into a cleaner control-vs-candidate comparison or otherwise fix the interleaved raw-capture lifecycle before interpreting the hold as a raw-audio result.
