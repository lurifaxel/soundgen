# Experiment: 180 Hz quiet-source candidate validation

## Status
- `failed`
- Start time: 2026-06-05:06-55-00
- End time: 2026-06-05:06-57-00

Approximate time spent on different stages in the experiment, e.g. diagnostics, waiting for phone GUI, etc. as seen in session transcripts.

- prep and note setup: 0 min

## Purpose
Validate the software-selected quiet-source `180 Hz` anti-tone candidate from the estimator search in a short live hold, using the quieter `0.04` source floor that stayed visible and the best `hann_taper_fft` secondary-path estimate from the recorded artifacts.

## Hypothesis
If the software-selected candidate from the quiet-source estimator search is used as the live seed, then the short `5 s` hold will improve relative to the earlier live `0.04` run, because the anti-tone starts from a candidate derived from the same quieter source-control capture rather than the louder one.

## Control
The previous live `180 Hz` quiet-source validation at source amplitude `0.04`, which still failed badly under the tracker.

## Variable
Use the software-selected quiet-source direct anti-tone candidate from the estimator search as the live seed, while keeping the same `180 Hz` quiet source floor and the same Mac anti path.

## Primary Metric
Raw `180 Hz` tone reduction at the phone mic during the final `5 s` hold.

## Stop Condition
Stop when the software-selected candidate improves the live hold versus the previous `0.04` run, or clearly fails again so we know the current controller still cannot stabilize the quiet spot.

## Setup
- Device(s): JBL Flip 5 source, MacBook Pro Speakers anti-noise, phone mic as measurement point
- Signal type: `180 Hz` tone
- Control path: `scripts/run_phone_quiet_spot_search.py`
- Important parameters: `--source-frequency-hz 180`, `--initial-anti-frequency-hz 180`, `--source-amplitude 0.04`, `--skip-source-calibration`, `--search-frequencies-hz 180`, `--seed-frequency-hz 180`, `--seed-amplitude 0.002129448323014388`, `--seed-phase-deg 119.01762406676411`, `--search-amplitudes 0.002129448323014388`, `--search-phases-deg 119.01762406676411`, `--final-hold-sec 5`, `--final-hold-segment-sec 5`, `--final-hold-relock-rounds 0`, `--final-hold-predictive-track`, `--final-hold-predictive-horizon-sec 0.15`, `--final-hold-predictive-amplitude-step 0.0025`, `--final-hold-raw-capture`
- Source settings: JBL Flip 5, generated source level `0.04`
- Anti-noise settings: MacBook Pro Speakers, Mac system volume `100`, no phone-side media-volume control in this flow
- Commit hash: current branch state before the live validation
- Hardware check: verify the prepared phone/Mac testbed is actually healthy before the validation; do not assume it from prior runs

## Setup Command
`./.venv/bin/python scripts/prepare_phone_testbed.py`

## Run Command
`./.venv/bin/python scripts/run_phone_quiet_spot_search.py --source-output-device "JBL Flip 5" --anti-output-device "MacBook Pro Speakers" --source-frequency-hz 180 --initial-anti-frequency-hz 180 --source-amplitude 0.04 --skip-source-calibration --search-frequencies-hz 180 --seed-frequency-hz 180 --seed-amplitude 0.002129448323014388 --seed-phase-deg 119.01762406676411 --search-amplitudes 0.002129448323014388 --search-phases-deg 119.01762406676411 --secondary-path-ir runs/mac_tone_benchmark/round_03/probe/20260602-084721/secondary_path_ir.npy --secondary-path-report runs/mac_tone_benchmark/round_03/probe/20260602-084721/secondary_path_report.json --final-hold-sec 5 --final-hold-segment-sec 5 --final-hold-relock-rounds 0 --final-hold-predictive-track --final-hold-predictive-horizon-sec 0.15 --final-hold-predictive-amplitude-step 0.0025 --final-hold-raw-capture`

## Procedure
1. Inspect the target UI/device state.
2. Create or update this note.
3. Verify the actual hardware in use, and do not assume a device chain from memory or prior runs.
4. Run the smallest meaningful test.
5. Repeat only if the result is surprising or borderline.

## Expected Failure Mode
The software-selected candidate is still too faint to hold, or the tracker falls back under low confidence and the final hold worsens again.

## Artifacts
- `runs/phone_quiet_spot_search/.../report.json`
- `runs/phone_quiet_spot_search/.../phone_mic_samples.jsonl`

## Results
- The software-selected quiet-source seed was used, but the live hold still failed.
- Final hold result: `reduction_db = -24.677365813386054`, `tone_reduction_db = -25.898276229609365`.
- The raw-audio tone score on the final hold was `-48.4447034525048 dBFS` versus `-74.34297968211416 dBFS` on the source-only control, so the candidate was clearly worse than control in the scored window.
- The tracker updated `12` times and fell back `8` times, then still drifted to `0.016552814583552223 @ 145.50671073123962 deg`.

## Decision
- `discard`

## Conclusion
The software-selected seed did not rescue the live hold. It may be a better software candidate than the earlier self-calibration seed, but the live controller still cannot hold the quiet spot in this geometry.

## Next Step
Keep the software-only estimator result as a reference, but move back to estimator/authority or controller changes rather than expecting the current hold path to stabilize.

## Notes
- The estimator search kept `hann_taper_fft` as the best method, but the direct anti candidate changed with the quieter control WAV.
- Keep the hold short and bounded; this is still just a check of whether the software-selected seed is better, not a long-hold attempt.
