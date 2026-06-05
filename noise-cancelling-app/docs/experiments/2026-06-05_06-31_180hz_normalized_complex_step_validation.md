# Experiment: 180 Hz normalized complex-step validation

## Status
- `failed`
- Start time: 2026-06-05:06-31-00
- End time: 2026-06-05:06-36-00

Approximate time spent on different stages in the experiment:

- prep and note setup: 0 min
- prep and note setup: 1 min
- hardware validation: 5 min

## Purpose
Check whether promoting the replay-winning normalized complex-step update into the live `180 Hz` predictive tracker improves the final hold in the current JBL/Mac/phone geometry.

## Hypothesis
If the live tracker uses the normalized complex-step update instead of the plain complex-step update, then the final `5 s` hold will stay closer to the confirmed `0.045 @ 354.15 deg` candidate and avoid the low-confidence collapse seen in the previous seeded predictive run, because the live controller now matches the best replay direction.

## Control
The same `180 Hz` seeded validation setup as the prior run, including the same JBL Flip 5 / MacBook Pro Speakers geometry, `0.06` source amplitude, and the same secondary-path seed artifacts.

## Variable
The live predictive tracker now uses normalized complex-step updates by default.

## Primary Metric
Raw `180 Hz` tone reduction at the phone mic during the final `5 s` hold.

## Stop Condition
Stop when the final hold either sustains at least `5 dB` raw-tone reduction, or fails clearly enough to show the normalized tracker still cannot stabilize the seeded candidate.

## Setup
- Device(s): JBL Flip 5 source, MacBook Pro Speakers anti-noise, phone mic as measurement point
- Signal type: `180 Hz` tone
- Control path: `scripts/run_phone_quiet_spot_search.py`
- Important parameters: `--source-amplitude 0.06`, `--skip-source-calibration`, `--secondary-path-ir runs/mac_tone_benchmark/round_03/probe/20260602-084721/secondary_path_ir.npy`, `--secondary-path-report runs/mac_tone_benchmark/round_03/probe/20260602-084721/secondary_path_report.json`, `--search-amplitudes 0.045`, `--search-phases-deg 354.15`, `--final-hold-sec 5`, `--final-hold-segment-sec 5`, `--final-hold-relock-rounds 0`, `--final-hold-predictive-track`, `--final-hold-predictive-horizon-sec 0.15`, `--final-hold-predictive-amplitude-step 0.0025`, `--final-hold-raw-capture`
- Source settings: JBL Flip 5, generated source level `0.06`
- Anti-noise settings: MacBook Pro Speakers, Mac system volume `100`, no phone-side media-volume control in this flow
- Commit hash: `4ff819ba5387f167c382748268cc4a33bcf52363`
- Hardware check: the prepared phone/Mac testbed is expected to remain available; re-run deterministic prep before the live validation if state drifted

## Setup Command
`./.venv/bin/python scripts/prepare_phone_testbed.py`

## Run Command
`./.venv/bin/python scripts/run_phone_quiet_spot_search.py --source-output-device "JBL Flip 5" --anti-output-device "MacBook Pro Speakers" --source-frequency-hz 180 --initial-anti-frequency-hz 180 --source-amplitude 0.06 --skip-source-calibration --search-frequencies-hz 180 --secondary-path-ir runs/mac_tone_benchmark/round_03/probe/20260602-084721/secondary_path_ir.npy --secondary-path-report runs/mac_tone_benchmark/round_03/probe/20260602-084721/secondary_path_report.json --search-amplitudes 0.045 --search-phases-deg 354.15 --final-hold-sec 5 --final-hold-segment-sec 5 --final-hold-relock-rounds 0 --final-hold-predictive-track --final-hold-predictive-horizon-sec 0.15 --final-hold-predictive-amplitude-step 0.0025 --final-hold-raw-capture`

## Procedure
1. Inspect the target UI/device state.
2. Create or update this note.
3. Verify the actual hardware in use, and do not assume a device chain from memory or prior runs.
4. Run the smallest meaningful test.
5. Repeat only if the result is surprising or borderline.

## Expected Failure Mode
The normalized tracker still freezes or drifts low-confidence and the final hold worsens relative to the short confirmation candidate.

## Artifacts
- `runs/phone_quiet_spot_search/20260605-063451_phone_quiet_spot_search/report.json`
- `runs/phone_quiet_spot_search/20260605-063451_phone_quiet_spot_search/phone_mic_samples.jsonl`
- `runs/phone_sine_null_sweep/20260604-112018_phone_sine_null_sweep/prep/20260604-112019_phone_testbed_setup/phone_raw_audio/raw_20260605-063545_ae1b7fa9_final_control_predictive_180hz.wav`
- `runs/phone_sine_null_sweep/20260604-112018_phone_sine_null_sweep/prep/20260604-112019_phone_testbed_setup/phone_raw_audio/raw_20260605-063554_0f86ca6f_final_hold_predictive_180hz.wav`

## Results
- The live tracker used normalized complex-step updates, but the 180 Hz seeded confirmation still did not produce a positive reduction.
- The final hold worsened badly: `reduction_db = -35.03462635813702` and `tone_reduction_db = -37.72237092081192`.
- The tracker only managed `update_count = 4` with `fallback_count = 16`, and the last freeze reason was `low_confidence`.
- The final hold candidate stayed near `0.0899` amplitude at `354.39 deg`, while the raw-audio control window was much quieter than the candidate.
- The 180 Hz source-only control raw-audio score was `-70.82 dBFS`, while the final hold raw-audio score was `-33.10 dBFS`.

## Decision
- `discard`

## Conclusion
The replay-winning normalized complex-step rule is not enough by itself in the live `180 Hz` geometry. The tracker still freezes on low confidence and the hold collapses into a much louder state than control, so the next improvement likely has to come from the estimator/authority side or a more informative feedback signal.

## Next Step
Revisit the `180 Hz` authority estimate and the feedback signal before trying another live hold. The current normalized tracker is not the fix.

## Notes
- The previous live seeded run ended with `low_confidence` after 10 updates and a badly worsened hold.
- This rerun exists specifically to test the replay-winning normalized update in the live path.
- The strongest replay variant still failed live, which is useful evidence that the remaining problem is not just the update rule.
