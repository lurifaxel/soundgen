# Experiment: 180 Hz quieter tie-break validation

## Status
- `failed`
- Start time: 2026-06-05:06-39-00
- End time: 2026-06-05:06-41-30

Approximate time spent on different stages in the experiment:

- prep and note setup: 0 min
- prep and note setup: 1 min
- hardware validation: 2 min

## Purpose
Check whether preferring the quieter candidate when 180 Hz scores tie keeps the live predictive hold closer to the lower-amplitude path-aware seed instead of snapping back to the louder candidate.

## Hypothesis
If tied candidates now prefer the quieter amplitude, then the live `180 Hz` hold will stay nearer to `0.045 @ 354.15 deg` and avoid the loud, low-confidence collapse seen in the previous rerun, because the harness will no longer break ties toward the louder `0.09` seed.

## Control
The same `180 Hz` seeded validation setup as the previous live rerun, including the same JBL Flip 5 / MacBook Pro Speakers geometry, `0.06` source amplitude, and the same secondary-path seed artifacts.

## Variable
When the short 180 Hz scores tie, the harness now prefers the quieter candidate amplitude.

## Primary Metric
Raw `180 Hz` tone reduction at the phone mic during the final `5 s` hold.

## Stop Condition
Stop when the final hold either improves relative to the loud tie-break run, or fails clearly enough to show the quieter tie-break is not enough by itself.

## Setup
- Device(s): JBL Flip 5 source, MacBook Pro Speakers anti-noise, phone mic as measurement point
- Signal type: `180 Hz` tone
- Control path: `scripts/run_phone_quiet_spot_search.py`
- Important parameters: `--source-frequency-hz 180`, `--initial-anti-frequency-hz 180`, `--source-amplitude 0.06`, `--skip-source-calibration`, `--search-frequencies-hz 180`, `--secondary-path-ir runs/mac_tone_benchmark/round_03/probe/20260602-084721/secondary_path_ir.npy`, `--secondary-path-report runs/mac_tone_benchmark/round_03/probe/20260602-084721/secondary_path_report.json`, `--search-amplitudes 0.045`, `--search-phases-deg 354.15`, `--final-hold-sec 5`, `--final-hold-segment-sec 5`, `--final-hold-relock-rounds 0`, `--final-hold-predictive-track`, `--final-hold-predictive-horizon-sec 0.15`, `--final-hold-predictive-amplitude-step 0.0025`, `--final-hold-raw-capture`
- Source settings: JBL Flip 5, generated source level `0.06`
- Anti-noise settings: MacBook Pro Speakers, Mac system volume `100`, no phone-side media-volume control in this flow
- Commit hash: `82f39793cfe3ed0ebfda0f1d49f5d826a4e1474a`
- Hardware check: the prepared phone/Mac testbed is expected to remain available; rerun deterministic prep before the live validation if state drifted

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
The quieter tie-break is not enough to overcome the low-confidence freeze or the authority imbalance, and the final hold still worsens.

## Artifacts
- `runs/phone_quiet_spot_search/20260605-064018_phone_quiet_spot_search/report.json`
- `runs/phone_quiet_spot_search/20260605-064018_phone_quiet_spot_search/phone_mic_samples.jsonl`
- `runs/phone_sine_null_sweep/20260604-112018_phone_sine_null_sweep/prep/20260604-112019_phone_testbed_setup/phone_raw_audio/raw_20260605-064112_b9176f3c_final_control_predictive_180hz.wav`
- `runs/phone_sine_null_sweep/20260604-112018_phone_sine_null_sweep/prep/20260604-112019_phone_testbed_setup/phone_raw_audio/raw_20260605-064121_2f270957_final_hold_predictive_180hz.wav`

## Results
- The quieter tie-break did what we wanted in selection: the confirmed candidate started at `0.008014 @ 335.773646 deg` instead of jumping to `0.09`.
- The live hold still failed, but it failed less badly than the louder tie-break run: `reduction_db = -23.31108656961764` and `tone_reduction_db = -26.707761315311373`.
- The tracker made `14` updates with `6` fallbacks, so it stayed active longer than the previous live run, but it still ended in a worse-than-control state.
- The final hold candidate drifted to `0.017486436101618125 @ 298.5622788049605 deg`.
- The source-only control raw-audio score was `-71.20512661659956 dBFS`; the final hold raw-audio score was `-44.497365301288184 dBFS`.

## Decision
- `tune`

## Conclusion
The quieter tie-break is a real improvement over the louder tie-resolution behavior, but it is not enough by itself. It improves the run from "very loud and very wrong" to "still wrong but less loud," which strongly suggests the remaining work is now about the estimator/feedback signal or the authority estimate rather than the tie-break alone.

## Next Step
Inspect whether the 180 Hz authority estimate or feedback signal can be strengthened enough to keep the lower-amplitude candidate stable. The tie-break fix is worth keeping, but it is not the final answer.

## Notes
- The quieter tie-break did improve the outcome relative to the prior live rerun, which is useful evidence that tie resolution mattered.
- The run still did not achieve a positive hold, so the next bottleneck is not tie selection alone.
