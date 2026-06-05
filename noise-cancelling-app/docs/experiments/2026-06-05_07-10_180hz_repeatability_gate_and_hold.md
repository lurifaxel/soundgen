# Experiment: 180 Hz repeatability gate and hold

## Status
- `done`
- Start time: 2026-06-05:07-10-00
- End time: 2026-06-05:07-16-00

Approximate time spent on different stages in the experiment, e.g. diagnostics, waiting for phone GUI, etc. as seen in session transcripts.

- prep and note setup: 0 min

## Purpose
Check whether the best raw-scored `180 Hz` candidate can repeat cleanly five times and whether the same calibrated seed can survive a `10 s` predictive hold in the current JBL/Mac/phone geometry.

## Hypothesis
If the candidate is seeded from the best raw-scored `180 Hz` live result and scored from raw WAV windows, then the repeatability gate should stay near the same candidate and the `10 s` hold should worsen less than the telemetry-only path, because the search and the hold are now using the same signal source.

## Control
The completed raw-score candidate validation run that found `0.006258 @ 191.173799 deg` but still failed the final hold.

## Variable
Repeat the best calibrated candidate five times and run the final hold with the same raw-scored seed plus bounded predictive tracking.

## Primary Metric
Raw `180 Hz` tone reduction at the phone mic during the repeated confirmation windows and the final `10 s` hold.

## Stop Condition
Stop when the five-repeat gate confirms the candidate repeatably and the `10 s` hold either stays positive enough to clear the target or clearly fails again so we know the current controller still cannot hold the quiet spot.

## Setup
- Device(s): JBL Flip 5 source, MacBook Pro Speakers anti-noise, phone mic as measurement point
- Signal type: `180 Hz` tone
- Control path: `scripts/run_phone_quiet_spot_search.py`
- Important parameters: `--source-frequency-hz 180`, `--initial-anti-frequency-hz 180`, `--source-amplitude 0.04`, `--skip-source-calibration`, `--search-frequencies-hz 180`, `--seed-frequency-hz 180`, `--seed-amplitude 0.006258`, `--seed-phase-deg 191.173799`, `--search-amplitudes 0.006258`, `--search-phases-deg 191.173799`, `--score-raw-capture`, `--confirmation-candidates 1`, `--confirmation-repeats 5`, `--confirmation-score-sec 1`, `--final-hold-sec 10`, `--final-hold-segment-sec 10`, `--final-hold-relock-rounds 0`, `--final-hold-predictive-track`, `--final-hold-predictive-horizon-sec 0.15`, `--final-hold-predictive-amplitude-step 0.0025`, `--final-hold-raw-capture`
- Source settings: JBL Flip 5, generated source level `0.04`
- Anti-noise settings: MacBook Pro Speakers, Mac system volume `100`, no phone-side media-volume control in this flow
- Commit hash: current branch state before the repeatability validation
- Hardware check: verify the prepared phone/Mac testbed is actually healthy before the validation; do not assume it from prior runs

## Setup Command
`./.venv/bin/python scripts/prepare_phone_testbed.py`

## Run Command
`./.venv/bin/python scripts/run_phone_quiet_spot_search.py --source-output-device "JBL Flip 5" --anti-output-device "MacBook Pro Speakers" --source-frequency-hz 180 --initial-anti-frequency-hz 180 --source-amplitude 0.04 --skip-source-calibration --search-frequencies-hz 180 --seed-frequency-hz 180 --seed-amplitude 0.006258 --seed-phase-deg 191.173799 --search-amplitudes 0.006258 --search-phases-deg 191.173799 --score-raw-capture --secondary-path-ir runs/mac_tone_benchmark/round_03/probe/20260602-084721/secondary_path_ir.npy --secondary-path-report runs/mac_tone_benchmark/round_03/probe/20260602-084721/secondary_path_report.json --confirmation-candidates 1 --confirmation-repeats 5 --confirmation-score-sec 1 --final-hold-sec 10 --final-hold-segment-sec 10 --final-hold-relock-rounds 0 --final-hold-predictive-track --final-hold-predictive-horizon-sec 0.15 --final-hold-predictive-amplitude-step 0.0025 --final-hold-raw-capture`

## Procedure
1. Inspect the target UI/device state.
2. Create or update this note.
3. Verify the actual hardware in use, and do not assume a device chain from memory or prior runs.
4. Run the smallest meaningful test.
5. Repeat only if the result is surprising or borderline.

## Expected Failure Mode
The candidate repeats, but the final hold still collapses or the tracker falls back under low confidence.

## Artifacts
- `runs/phone_quiet_spot_search/20260605-071133_phone_quiet_spot_search/report.json`
- `runs/phone_quiet_spot_search/20260605-071133_phone_quiet_spot_search/phone_mic_samples.jsonl`
- `runs/phone_sine_null_sweep/20260604-112018_phone_sine_null_sweep/prep/20260604-112019_phone_testbed_setup/phone_raw_audio/raw_20260605-071207_27f8ac1a_baseline_180hz.wav`
- `runs/phone_sine_null_sweep/20260604-112018_phone_sine_null_sweep/prep/20260604-112019_phone_testbed_setup/phone_raw_audio/raw_20260605-071217_96f53394_grid_002_180hz.wav`
- `runs/phone_sine_null_sweep/20260604-112018_phone_sine_null_sweep/prep/20260604-112019_phone_testbed_setup/phone_raw_audio/raw_20260605-071253_f406fa0a_final_control_predictive_180hz.wav`
- `runs/phone_sine_null_sweep/20260604-112018_phone_sine_null_sweep/prep/20260604-112019_phone_testbed_setup/phone_raw_audio/raw_20260605-071309_4203557d_final_hold_predictive_180hz.wav`

## Results
- The five-repeat confirmation gate passed on the same seeded candidate `0.006258 @ 191.173799 deg`.
- Confirmation repeats were stable enough to keep the same candidate and produced a mean raw reduction of about `-20.78 dB` versus source-only.
- The final predictive hold still failed badly: `reduction_db = -26.316551680460982`, `tone_reduction_db = -29.222957421026486`.
- The tracker ran for the full `10 s` hold with `30` updates and `9` fallbacks, then still froze late under low confidence.
- The final hold raw score stayed worse than the source-only control, so the repeatability gate was not enough to make the hold stable.

## Decision
- `tune`

## Conclusion
The best raw-scored `180 Hz` candidate is repeatable, but the hold still loses badly. That means the score signal is now good enough to confirm the candidate, but the remaining problem is controller stability and authority balance during the hold.

## Next Step
Tune the controller/authority balance around the same raw-scored candidate instead of broadening the search.

## Notes
- Keep the run bounded to the one best candidate from the raw-scored live validation.
- If the repeatability gate fails, the current controller still needs authority or update-rule work rather than more search.
