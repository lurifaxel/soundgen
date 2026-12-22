# Experiment: 180 Hz interleaved fixed-hold comparison

## Status
- `done`
- Start time: 2026-06-05:07-18-00
- End time: 2026-06-05:07-22-53

Approximate time spent on different stages in the experiment, e.g. diagnostics, waiting for phone GUI, etc. as seen in session transcripts.

- prep and note setup: 0 min

## Purpose
Compare the best fixed `180 Hz` candidate from the no-tracking hold run against source-only control using interleaved scoring, so we can tell whether the candidate itself is better than the predictive hold that kept freezing and drifting.

## Hypothesis
If the fixed candidate is interleaved with source-only control, then the raw-tone reduction should be clearer and less sensitive to tracker behavior, because the candidate can be judged without predictive updates moving it away from the repeatable seed.

## Control
The predictive hold run that used the repeatable raw-scored `0.006258 @ 191.173799 deg` candidate and still failed badly.

## Variable
Keep tracking off, use the fixed-hold winner from the no-tracking run, and interleave source-only control against the candidate during the `10 s` hold.

## Primary Metric
Raw `180 Hz` tone reduction at the phone mic during the interleaved `10 s` hold.

## Stop Condition
Stop when the fixed candidate either beats the predictive hold or clearly fails the same way, so we know whether the hold collapse is mostly a tracker problem or still a candidate/authority problem.

## Setup
- Device(s): JBL Flip 5 source, MacBook Pro Speakers anti-noise, phone mic as measurement point
- Signal type: `180 Hz` tone
- Control path: `scripts/run_phone_quiet_spot_search.py`
- Important parameters: `--source-frequency-hz 180`, `--initial-anti-frequency-hz 180`, `--source-amplitude 0.04`, `--skip-source-calibration`, `--search-frequencies-hz 180`, `--seed-frequency-hz 180`, `--seed-amplitude 0.004257`, `--seed-phase-deg 106.231761`, `--search-amplitudes 0.004257`, `--search-phases-deg 106.231761`, `--score-raw-capture`, `--confirmation-candidates 1`, `--confirmation-repeats 5`, `--confirmation-score-sec 1`, `--final-hold-sec 10`, `--final-hold-segment-sec 10`, `--final-hold-relock-rounds 0`, `--interleave-control`, `--final-hold-raw-capture`
- Source settings: JBL Flip 5, generated source level `0.04`
- Anti-noise settings: MacBook Pro Speakers, Mac system volume `100`, no phone-side media-volume control in this flow
- Commit hash: current branch state before the interleaved fixed-hold comparison
- Hardware check: verify the prepared phone/Mac testbed is actually healthy before the validation; do not assume it from prior runs

## Setup Command
`./.venv/bin/python scripts/prepare_phone_testbed.py`

## Run Command
`./.venv/bin/python scripts/run_phone_quiet_spot_search.py --source-output-device "JBL Flip 5" --anti-output-device "MacBook Pro Speakers" --source-frequency-hz 180 --initial-anti-frequency-hz 180 --source-amplitude 0.04 --skip-source-calibration --search-frequencies-hz 180 --seed-frequency-hz 180 --seed-amplitude 0.004257 --seed-phase-deg 106.231761 --search-amplitudes 0.004257 --search-phases-deg 106.231761 --score-raw-capture --secondary-path-ir runs/mac_tone_benchmark/round_03/probe/20260602-084721/secondary_path_ir.npy --secondary-path-report runs/mac_tone_benchmark/round_03/probe/20260602-084721/secondary_path_report.json --confirmation-candidates 1 --confirmation-repeats 5 --confirmation-score-sec 1 --final-hold-sec 10 --final-hold-segment-sec 10 --final-hold-relock-rounds 0 --interleave-control --final-hold-raw-capture`

## Procedure
1. Inspect the target UI/device state.
2. Create or update this note.
3. Verify the actual hardware in use, and do not assume a device chain from memory or prior runs.
4. Run the smallest meaningful test.
5. Repeat only if the result is surprising or borderline.

## Expected Failure Mode
The fixed candidate still loses once compared against source-only control, which would mean the candidate itself is weak even when the tracker is removed.

## Artifacts
- `runs/phone_quiet_spot_search/.../report.json`
- `runs/phone_quiet_spot_search/.../phone_mic_samples.jsonl`
- `runs/phone_sine_null_sweep/.../phone_raw_audio/*.wav`

## Results
- The interleaved fixed hold outperformed the predictive hold on the tone metric, even though it still missed the `10 dB` success gate.
- The final `10 s` hold reached `tone_reduction_db = 3.6125392429128027` and `reduction_db = -1.4336440892236482`.
- That is materially better than the earlier collapsing predictive hold and shows the candidate itself is stronger than the tracker-mediated version.

## Decision
- `tune`

## Conclusion
The fixed candidate is better than the predictive tracker on this geometry, but the result is still below the desired pass threshold. The next work should focus on tracker handoff and authority balance, not on wider candidate search.

## Next Step
Tune the tracker handoff around the repeatable fixed candidate, then re-run the hold to see whether the predictive path can avoid dragging the candidate below the fixed-hold baseline.

## Notes
- The previous no-tracking run surfaced a different repeatable candidate, but it did not include a direct control comparison.
- This interleaved run is the first direct evidence that the fixed candidate itself can outperform the predictive hold.
