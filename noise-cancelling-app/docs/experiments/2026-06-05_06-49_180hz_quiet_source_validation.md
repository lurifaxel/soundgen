# Experiment: 180 Hz quiet-source validation

## Status
- `failed`
- Start time: 2026-06-05:06-49-00
- End time: 2026-06-05:06-51-00

Approximate time spent on different stages in the experiment, e.g. diagnostics, waiting for phone GUI, etc. as seen in session transcripts.

- prep and note setup: 0 min

## Purpose
Check whether lowering the JBL source to the quietest still-visible `180 Hz` level improves the live quiet-spot hold enough to make the anti-tone less faint and the predictive tracker more stable.

## Hypothesis
If the source amplitude is lowered from `0.06` to `0.04` while staying visible at the phone mic, then the anti-tone will have a better chance to compete with the source and the final hold will worsen less, because the source is no longer dominating the geometry as much.

## Control
The previous `180 Hz` live quiet-source validation at source amplitude `0.06` in the same JBL/Mac/phone geometry.

## Variable
Lower the generated JBL source amplitude to `0.04` while keeping the rest of the geometry, secondary-path seed, and predictive hold logic unchanged.

## Primary Metric
Raw `180 Hz` tone reduction at the phone mic during the final hold.

## Stop Condition
Stop when the lower source level either yields a better final-hold reduction than the `0.06` baseline, or clearly fails and shows that `0.04` is too quiet to support the next validation step.

## Setup
- Device(s): JBL Flip 5 source, MacBook Pro Speakers anti-noise, phone mic as measurement point
- Signal type: `180 Hz` tone
- Control path: `scripts/run_phone_quiet_spot_search.py`
- Important parameters: `--source-frequency-hz 180`, `--initial-anti-frequency-hz 180`, `--source-amplitude 0.04`, `--skip-source-calibration`, `--search-frequencies-hz 180`, `--secondary-path-ir runs/mac_tone_benchmark/round_03/probe/20260602-084721/secondary_path_ir.npy`, `--secondary-path-report runs/mac_tone_benchmark/round_03/probe/20260602-084721/secondary_path_report.json`, `--search-amplitudes 0.045`, `--search-phases-deg 354.15`, `--final-hold-sec 5`, `--final-hold-segment-sec 5`, `--final-hold-relock-rounds 0`, `--final-hold-predictive-track`, `--final-hold-predictive-horizon-sec 0.15`, `--final-hold-predictive-amplitude-step 0.0025`, `--final-hold-raw-capture`
- Source settings: JBL Flip 5, generated source level `0.04`
- Anti-noise settings: MacBook Pro Speakers, Mac system volume `100`, no phone-side media-volume control in this flow
- Commit hash: current branch state before the live validation
- Hardware check: verify the prepared phone/Mac testbed is actually healthy before the validation; do not assume it from prior runs

## Setup Command
`./.venv/bin/python scripts/prepare_phone_testbed.py`

## Run Command
`./.venv/bin/python scripts/run_phone_quiet_spot_search.py --source-output-device "JBL Flip 5" --anti-output-device "MacBook Pro Speakers" --source-frequency-hz 180 --initial-anti-frequency-hz 180 --source-amplitude 0.04 --skip-source-calibration --search-frequencies-hz 180 --secondary-path-ir runs/mac_tone_benchmark/round_03/probe/20260602-084721/secondary_path_ir.npy --secondary-path-report runs/mac_tone_benchmark/round_03/probe/20260602-084721/secondary_path_report.json --search-amplitudes 0.045 --search-phases-deg 354.15 --final-hold-sec 5 --final-hold-segment-sec 5 --final-hold-relock-rounds 0 --final-hold-predictive-track --final-hold-predictive-horizon-sec 0.15 --final-hold-predictive-amplitude-step 0.0025 --final-hold-raw-capture`

## Procedure
1. Inspect the target UI/device state.
2. Create or update this note.
3. Verify the actual hardware in use, and do not assume a device chain from memory or prior runs.
4. Run the smallest meaningful test.
5. Repeat only if the result is surprising or borderline.

## Expected Failure Mode
The quieter source is still visible but the anti-tone remains too faint, or the source becomes too quiet to support a stable controller input and the final hold still collapses.

## Artifacts
- `runs/phone_quiet_spot_search/.../report.json`
- `runs/phone_quiet_spot_search/.../phone_mic_samples.jsonl`
- `runs/phone_sine_null_sweep/.../phone_raw_audio/*.wav`

## Results
- The `0.04` source was visible enough for the run to start, but it did not stabilize the hold.
- The selected candidate started as a very small quiet candidate (`0.004716 @ 322.267063 deg`) after the authority/self-calibration step, but the predictive hold still drifted.
- Final hold result: `reduction_db = -22.90323150176898`, `tone_reduction_db = -26.34386467383301`.
- The final hold raw-audio score was worse than the source-only control: control tone score `-76.060698999055 dBFS` vs final hold tone score `-49.716834325221996 dBFS`.
- The tracker updated `6` times and fell back `14` times before freezing under `low_confidence`.

## Decision
- `discard`

## Conclusion
Lowering the source to `0.04` did not make the live `180 Hz` hold viable. The anti-tone was still too faint and the tracker still failed to keep the null centered, so the remaining problem is controller and authority stability rather than just the source default.

## Next Step
Keep the quieter source evidence, but move the next algorithm work back toward the estimator / feedback signal or authority balance instead of lowering the source further.

## Notes
- The source visibility sweep showed `0.04` is still visible, so this is a reasonable next test.
- The authority refresh at `0.04` showed usable source visibility and strong anti-to-source authority, so the lower source level should be viable if the controller can hold it.
