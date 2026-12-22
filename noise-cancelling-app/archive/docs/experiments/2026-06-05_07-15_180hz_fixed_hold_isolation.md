# Experiment: 180 Hz fixed-hold isolation

## Status
- `done`
- Start time: 2026-06-05:07-15-00
- End time: 2026-06-05:07-17-48

Approximate time spent on different stages in the experiment, e.g. diagnostics, waiting for phone GUI, etc. as seen in session transcripts.

- prep and note setup: 0 min

## Purpose
Check whether the repeatable raw-scored `180 Hz` candidate holds better when the predictive tracker is disabled, so we can tell whether the tracker is helping or hurting the final hold.

## Hypothesis
If the confirmed `0.006258 @ 191.173799 deg` candidate is held fixed for the full `10 s`, then the raw-tone reduction should worsen less than the predictive version, because the tracker was already freezing under low confidence and drifting the candidate away from the repeatable seed.

## Control
The completed repeatability-gate run with bounded predictive tracking enabled.

## Variable
Keep the same `180 Hz` seed candidate, raw-audio scoring, and quiet `0.04` source floor, but disable predictive tracking during the `10 s` hold.

## Primary Metric
Raw `180 Hz` tone reduction at the phone mic during the final `10 s` hold.

## Stop Condition
Stop when the fixed hold either does better than the predictive hold or clearly fails the same way, so we know whether the tracker is the main thing making the hold worse.

## Setup
- Device(s): JBL Flip 5 source, MacBook Pro Speakers anti-noise, phone mic as measurement point
- Signal type: `180 Hz` tone
- Control path: `scripts/run_phone_quiet_spot_search.py`
- Important parameters: `--source-frequency-hz 180`, `--initial-anti-frequency-hz 180`, `--source-amplitude 0.04`, `--skip-source-calibration`, `--search-frequencies-hz 180`, `--seed-frequency-hz 180`, `--seed-amplitude 0.006258`, `--seed-phase-deg 191.173799`, `--search-amplitudes 0.006258`, `--search-phases-deg 191.173799`, `--score-raw-capture`, `--confirmation-candidates 1`, `--confirmation-repeats 5`, `--confirmation-score-sec 1`, `--final-hold-sec 10`, `--final-hold-segment-sec 10`, `--final-hold-relock-rounds 0`, `--final-hold-raw-capture`
- Source settings: JBL Flip 5, generated source level `0.04`
- Anti-noise settings: MacBook Pro Speakers, Mac system volume `100`, no phone-side media-volume control in this flow
- Commit hash: current branch state before the fixed-hold comparison
- Hardware check: verify the prepared phone/Mac testbed is actually healthy before the validation; do not assume it from prior runs

## Setup Command
`./.venv/bin/python scripts/prepare_phone_testbed.py`

## Run Command
`./.venv/bin/python scripts/run_phone_quiet_spot_search.py --source-output-device "JBL Flip 5" --anti-output-device "MacBook Pro Speakers" --source-frequency-hz 180 --initial-anti-frequency-hz 180 --source-amplitude 0.04 --skip-source-calibration --search-frequencies-hz 180 --seed-frequency-hz 180 --seed-amplitude 0.006258 --seed-phase-deg 191.173799 --search-amplitudes 0.006258 --search-phases-deg 191.173799 --score-raw-capture --secondary-path-ir runs/mac_tone_benchmark/round_03/probe/20260602-084721/secondary_path_ir.npy --secondary-path-report runs/mac_tone_benchmark/round_03/probe/20260602-084721/secondary_path_report.json --confirmation-candidates 1 --confirmation-repeats 5 --confirmation-score-sec 1 --final-hold-sec 10 --final-hold-segment-sec 10 --final-hold-relock-rounds 0 --final-hold-raw-capture`

## Procedure
1. Inspect the target UI/device state.
2. Create or update this note.
3. Verify the actual hardware in use, and do not assume a device chain from memory or prior runs.
4. Run the smallest meaningful test.
5. Repeat only if the result is surprising or borderline.

## Expected Failure Mode
The fixed hold still loses badly, which would mean the candidate itself is not enough and the tracker is not the only problem.

## Artifacts
- `runs/phone_quiet_spot_search/.../report.json`
- `runs/phone_quiet_spot_search/.../phone_mic_samples.jsonl`
- `runs/phone_sine_null_sweep/.../phone_raw_audio/*.wav`

## Results
- The fixed-hold isolation run surfaced a new repeatable candidate at `0.004167 @ 28.247771`.
- Because the hold was not interleaved with source-only control, it did not provide a direct reduction comparison.
- The raw capture for the candidate uploaded successfully, but the run should be treated as a seed-finding step rather than a final comparison.

## Decision
- `repeat`

## Conclusion
The fixed hold surfaced a healthier candidate than the earlier predictive path, but it still needed a direct source-only comparison before we could judge whether the candidate itself was good enough.

## Next Step
Run the same repeatable `180 Hz` candidate with interleaved source-only control so the fixed hold can be compared directly against the predictive hold.

## Notes
- The repeatability gate already showed the candidate itself is coherent over short repeats.
- If the fixed hold is materially better, the next work should focus on tracker handoff instead of candidate search.
