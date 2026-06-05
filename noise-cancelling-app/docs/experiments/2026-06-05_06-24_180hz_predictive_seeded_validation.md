# Experiment: 180 Hz predictive seeded validation

## Status
- `failed`
- Start time: 2026-06-05:06-24-18
- End time: 2026-06-05:06-24-44

Approximate time spent on different stages in the experiment:

- setup and warmup: 3 min
- baseline, grid, confirmation, and hold: 4 min

## Purpose
Check whether the calibrated `180 Hz` path-aware seed plus bounded predictive tracking can sustain a quiet-spot hold in the current JBL/Mac/phone geometry.

## Hypothesis
If we start from the calibrated path-aware seed and let the predictive tracker make bounded complex-step updates, then the raw tone metric will stay at or below the calibrated candidate during the hold, because the tracker now has a better starting point and a real raw-audio score.

## Control
Fixed `180 Hz` source at `0.06` amplitude with the same JBL Flip 5 and MacBook Pro Speakers geometry, scored against the source-only control window.

## Variable
Path-aware seeded anti-tone plus bounded predictive tracking during the final hold.

## Primary Metric
Raw `180 Hz` tone reduction at the phone mic during the final hold.

## Stop Condition
Stop if the final hold worsens the raw tone metric, clips, or cannot hold the candidate near the calibrated seed for the full `5 s` window.

## Setup
- Device(s): JBL Flip 5 source, MacBook Pro Speakers anti-noise, phone mic as measurement point
- Signal type: `180 Hz` tone
- Control path: `scripts/run_phone_quiet_spot_search.py`
- Important parameters: `--source-amplitude 0.06`, `--skip-source-calibration`, `--search-amplitudes 0.045`, `--search-phases-deg 354.15`, `--final-hold-sec 5`, `--final-hold-segment-sec 5`, `--final-hold-relock-rounds 0`, `--final-hold-predictive-track`, `--final-hold-predictive-horizon-sec 0.15`, `--final-hold-predictive-amplitude-step 0.0025`
- Source settings: JBL Flip 5, generated source level `0.06`
- Anti-noise settings: MacBook Pro Speakers, Mac system volume left at the known audible `100`, anti-tone searched around the path-aware seed; there is no phone-side media-volume control in this flow
- Commit hash: `607e07e62004d15c627a7764c8ba531cb91daf8e`
- Hardware check: Android phone path was connected and the phone server raw-audio upload path was available through the prepared testbed

## Setup Command
Deterministic phone/Mac prep was already in place from the prepared testbed:
`./.venv/bin/python scripts/prepare_phone_testbed.py`

## Run Command
`./.venv/bin/python scripts/run_phone_quiet_spot_search.py --source-output-device "JBL Flip 5" --anti-output-device "MacBook Pro Speakers" --source-amplitude 0.06 --skip-source-calibration --secondary-path-ir runs/mac_tone_benchmark/round_03/probe/20260602-084721/secondary_path_ir.npy --secondary-path-report runs/mac_tone_benchmark/round_03/probe/20260602-084721/secondary_path_report.json --search-amplitudes 0.045 --search-phases-deg 354.15 --final-hold-sec 5 --final-hold-segment-sec 5 --final-hold-relock-rounds 0 --final-hold-predictive-track --final-hold-predictive-horizon-sec 0.15 --final-hold-predictive-amplitude-step 0.0025`

## Procedure
1. Inspect the target UI/device state.
2. Create or update this note.
3. Verify the actual hardware in use, and do not assume a device chain from memory or prior runs.
4. Run the smallest meaningful test.
5. Repeat only if the result is surprising or borderline.

## Expected Failure Mode
The calibrated seed should still collapse during the hold if the predictive tracker cannot keep up with the real raw-audio error signal.

## Artifacts
- `runs/phone_secondary_path_validation_predictive_seeded/20260605-062418_phone_quiet_spot_search/config.json`
- `runs/phone_secondary_path_validation_predictive_seeded/20260605-062418_phone_quiet_spot_search/report.json`
- `runs/phone_secondary_path_validation_predictive_seeded/20260605-062418_phone_quiet_spot_search/phone_mic_samples.jsonl`
- `runs/phone_sine_null_sweep/20260604-112018_phone_sine_null_sweep/prep/20260604-112019_phone_testbed_setup/phone_raw_audio/raw_20260605-062428_7c176c1e_final_control_predictive_180hz.wav`
- `runs/phone_sine_null_sweep/20260604-112018_phone_sine_null_sweep/prep/20260604-112019_phone_testbed_setup/phone_raw_audio/raw_20260605-062436_15773724_final_hold_predictive_180hz.wav`

## Results
- Baseline `180 Hz` source-only score stayed weakly measurable and finite.
- The grid candidate `0.045 @ 354.15 deg` looked promising in confirmation, with `tone_reduction_mean_db = 9.896487142298795` and `reduction_mean_db = 4.618845637765332`.
- The final predictive hold failed.
- Final hold raw-audio metrics worsened to `reduction_db = -34.24310414365577` and `tone_reduction_db = -36.75995121286335`.
- The predictive tracker reported `update_count = 10` and `freeze_reason = low_confidence`, so it moved but did not stabilize the candidate.

## Decision
- `tune`

## Conclusion
The path-aware seed is better than the earlier exact inverse, but it is still not stable enough for a `5 s` predictive hold in this geometry. The failure now looks like a tracker/authority issue, not a raw artifact plumbing issue.

## Next Step
Tighten the seeded `180 Hz` predictor around the `0.045 @ 354.15 deg` neighborhood and check whether the hold can stay near the confirmed candidate without falling back to a louder, worse state.

## Notes
The live anti-tone is now plausible enough to confirm in short windows, but the hold is still too fragile. The next iteration should treat faintness/authority as a first-class failure mode and avoid broad searches.
