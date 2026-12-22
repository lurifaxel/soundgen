# Experiment: 180 Hz raw-score candidate validation

## Status
- `done`
 - Start time: 2026-06-05:07-02-00
- End time: 2026-06-05:07-07-00

Approximate time spent on different stages in the experiment, e.g. diagnostics, waiting for phone GUI, etc. as seen in session transcripts.

- prep and note setup: 0 min

## Purpose
Check whether switching the short candidate scoring path to raw-audio scoring changes the `180 Hz` live selection enough to improve the final hold in the quiet-source geometry.

## Hypothesis
If the candidate grid and confirmation steps are scored from raw WAV windows instead of telemetry, then the live search should choose a better anti-tone seed and the final hold should worsen less, because the ranking will be based on the same signal that the final hold already uses.

## Control
The previous quiet-source live validation at `0.04`, which still failed when the candidate grid was scored from telemetry.

## Variable
Enable raw-audio scoring for the baseline, candidate grid, and confirmation steps while keeping the same `180 Hz` quiet source floor and the same final hold path.

## Primary Metric
Raw `180 Hz` tone reduction at the phone mic during the final `5 s` hold.

## Stop Condition
Stop when the raw-score candidate path improves the final hold versus the telemetry-scored live run, or clearly fails again so we know raw scoring was not enough by itself.

## Setup
- Device(s): JBL Flip 5 source, MacBook Pro Speakers anti-noise, phone mic as measurement point
- Signal type: `180 Hz` tone
- Control path: `scripts/run_phone_quiet_spot_search.py`
- Important parameters: `--source-frequency-hz 180`, `--initial-anti-frequency-hz 180`, `--source-amplitude 0.04`, `--skip-source-calibration`, `--search-frequencies-hz 180`, `--score-raw-capture`, `--final-hold-sec 5`, `--final-hold-segment-sec 5`, `--final-hold-relock-rounds 0`, `--final-hold-predictive-track`, `--final-hold-predictive-horizon-sec 0.15`, `--final-hold-predictive-amplitude-step 0.0025`, `--final-hold-raw-capture`
- Source settings: JBL Flip 5, generated source level `0.04`
- Anti-noise settings: MacBook Pro Speakers, Mac system volume `100`, no phone-side media-volume control in this flow
- Commit hash: current branch state before the raw-score validation
- Hardware check: verify the prepared phone/Mac testbed is actually healthy before the validation; do not assume it from prior runs

## Setup Command
`./.venv/bin/python scripts/prepare_phone_testbed.py`

## Run Command
`./.venv/bin/python scripts/run_phone_quiet_spot_search.py --source-output-device "JBL Flip 5" --anti-output-device "MacBook Pro Speakers" --source-frequency-hz 180 --initial-anti-frequency-hz 180 --source-amplitude 0.04 --skip-source-calibration --search-frequencies-hz 180 --score-raw-capture --secondary-path-ir runs/mac_tone_benchmark/round_03/probe/20260602-084721/secondary_path_ir.npy --secondary-path-report runs/mac_tone_benchmark/round_03/probe/20260602-084721/secondary_path_report.json --final-hold-sec 5 --final-hold-segment-sec 5 --final-hold-relock-rounds 0 --final-hold-predictive-track --final-hold-predictive-horizon-sec 0.15 --final-hold-predictive-amplitude-step 0.0025 --final-hold-raw-capture`

## Procedure
1. Inspect the target UI/device state.
2. Create or update this note.
3. Verify the actual hardware in use, and do not assume a device chain from memory or prior runs.
4. Run the smallest meaningful test.
5. Repeat only if the result is surprising or borderline.

## Expected Failure Mode
Raw candidate scoring is still too flat or too noisy to change the live selection, and the final hold still collapses.

## Artifacts
- `runs/phone_quiet_spot_search/20260605-070327_phone_quiet_spot_search/report.json`
- `runs/phone_quiet_spot_search/20260605-070327_phone_quiet_spot_search/phone_mic_samples.jsonl`
- `runs/phone_sine_null_sweep/20260604-112018_phone_sine_null_sweep/prep/20260604-112019_phone_testbed_setup/phone_raw_audio/raw_20260605-070401_bfaa5e33_baseline_180hz.wav`
- `runs/phone_sine_null_sweep/20260604-112018_phone_sine_null_sweep/prep/20260604-112019_phone_testbed_setup/phone_raw_audio/raw_20260605-070413_b3eca9dc_grid_002_180hz.wav`
- `runs/phone_sine_null_sweep/20260604-112018_phone_sine_null_sweep/prep/20260604-112019_phone_testbed_setup/phone_raw_audio/raw_20260605-070550_b637d438_final_control_predictive_180hz.wav`
- `runs/phone_sine_null_sweep/20260604-112018_phone_sine_null_sweep/prep/20260604-112019_phone_testbed_setup/phone_raw_audio/raw_20260605-070601_2fe606c7_final_hold_predictive_180hz.wav`

## Results
- Raw-audio scoring changed the live ranking materially. The baseline raw window was `-53.955120244816754 dBFS`, and the best grid candidate landed at `-33.79728705672672 dBFS` instead of tying flat with telemetry.
- The confirmed best candidate stayed at `0.006258 @ 191.173799 deg`, with two confirming repeats and a mean raw reduction of about `-19.83 dB` versus source-only.
- The final predictive hold still failed: `reduction_db = -25.350050927245753`, `tone_reduction_db = -28.924415230696226`, so the candidate was still worse than control in the scored window.
- The final hold used the same raw-audio score path and produced real uploaded WAV artifacts for both control and candidate windows.

## Decision
- `discard`

## Conclusion
The raw-audio candidate scoring path fixed the flat-tie pathology and made the live ranking meaningful, but it did not stabilize the final hold. The controller still loses the quiet spot in this geometry even when the search is scored from the same raw WAV signal used by the hold.

## Next Step
Keep the raw-audio score path, but move on to controller/authority tuning rather than expecting raw scoring alone to rescue the hold.

## Notes
- The baseline, candidate, and confirmation steps are now raw-audio-scored when the new flag is on.
- Keep the hold short; this is still a bounded validation, not a long hold.
