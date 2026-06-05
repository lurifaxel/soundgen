# Experiment: 180 Hz tracker-gate handoff

## Status
- `done`
- Start time: 2026-06-05:07-25-00
- End time: 2026-06-05:07-28-16

Approximate time spent on different stages in the experiment, e.g. diagnostics, waiting for phone GUI, etc. as seen in session transcripts.

- prep and note setup: 0 min

## Purpose
Check whether the gated predictive tracker can preserve the fixed-hold `180 Hz` winner from the interleaved comparison instead of drifting it away during the `10 s` hold.

## Hypothesis
If the predictive tracker only updates when the telemetry confidence is strong enough, then the `10 s` hold should worsen less than before, because the tracker will stop chasing the low-confidence windows that previously dragged the candidate away from the repeatable seed.

## Control
The interleaved fixed-hold comparison that held the same candidate without predictive tracking and produced a positive `180 Hz` reduction relative to source-only control.

## Variable
Keep the same fixed-hold winner as the seed, but enable the predictive tracker with a higher confidence gate so it only makes bounded updates when the telemetry is strong enough.

## Primary Metric
Raw `180 Hz` tone reduction at the phone mic during the final `10 s` predictive hold.

## Stop Condition
Stop when the gated tracker either keeps the fixed candidate from collapsing or clearly fails again, so we know whether the gating change is enough for tracker handoff.

## Setup
- Device(s): JBL Flip 5 source, MacBook Pro Speakers anti-noise, phone mic as measurement point
- Signal type: `180 Hz` tone
- Control path: `scripts/run_phone_quiet_spot_search.py`
- Important parameters: `--source-frequency-hz 180`, `--initial-anti-frequency-hz 180`, `--source-amplitude 0.04`, `--skip-source-calibration`, `--search-frequencies-hz 180`, `--seed-frequency-hz 180`, `--seed-amplitude 0.004167`, `--seed-phase-deg 28.247771`, `--search-amplitudes 0.004167`, `--search-phases-deg 28.247771`, `--score-raw-capture`, `--confirmation-candidates 1`, `--confirmation-repeats 5`, `--confirmation-score-sec 1`, `--final-hold-sec 10`, `--final-hold-segment-sec 10`, `--final-hold-relock-rounds 0`, `--final-hold-predictive-track`, `--final-hold-predictive-min-confidence-db 4.5`, `--final-hold-raw-capture`
- Source settings: JBL Flip 5, generated source level `0.04`
- Anti-noise settings: MacBook Pro Speakers, Mac system volume `100`, no phone-side media-volume control in this flow
- Commit hash: current branch state before the tracker-gate handoff run
- Hardware check: verify the prepared phone/Mac testbed is actually healthy before the validation; do not assume it from prior runs

## Setup Command
`./.venv/bin/python scripts/prepare_phone_testbed.py`

## Run Command
`./.venv/bin/python scripts/run_phone_quiet_spot_search.py --source-output-device "JBL Flip 5" --anti-output-device "MacBook Pro Speakers" --source-frequency-hz 180 --initial-anti-frequency-hz 180 --source-amplitude 0.04 --skip-source-calibration --search-frequencies-hz 180 --seed-frequency-hz 180 --seed-amplitude 0.004167 --seed-phase-deg 28.247771 --search-amplitudes 0.004167 --search-phases-deg 28.247771 --score-raw-capture --secondary-path-ir runs/mac_tone_benchmark/round_03/probe/20260602-084721/secondary_path_ir.npy --secondary-path-report runs/mac_tone_benchmark/round_03/probe/20260602-084721/secondary_path_report.json --confirmation-candidates 1 --confirmation-repeats 5 --confirmation-score-sec 1 --final-hold-sec 10 --final-hold-segment-sec 10 --final-hold-relock-rounds 0 --final-hold-predictive-track --final-hold-predictive-min-confidence-db 4.5 --final-hold-raw-capture`

## Procedure
1. Inspect the target UI/device state.
2. Create or update this note.
3. Verify the actual hardware in use, and do not assume a device chain from memory or prior runs.
4. Run the smallest meaningful test.
5. Repeat only if the result is surprising or borderline.

## Expected Failure Mode
The tracker still drifts away from the fixed candidate or freezes too often, so the final hold remains worse than the fixed-hold comparison.

## Artifacts
- `runs/phone_quiet_spot_search/.../report.json`
- `runs/phone_quiet_spot_search/.../phone_mic_samples.jsonl`
- `runs/phone_sine_null_sweep/.../phone_raw_audio/*.wav`

## Results
- The gated predictive tracker improved the hold compared with the earlier fully collapsing predictive runs, but it still did not meet the `10 dB` success gate.
- The best repeated seed before the hold was `0.004131 @ 187.321403`.
- The final `10 s` predictive hold ended at `reduction_db = 0.07480023472236752` and `tone_reduction_db = 1.676496071980381`, with `update_count = 39` and `fallback_count = 0`.
- The raw-scored hold still failed the success gate, but it was materially better than the earlier negative predictive-hold runs.
- The final report's candidate raw-audio artifact was incomplete, so the hold result should be treated as suggestive rather than a perfect raw-audio comparison.

## Decision
- `tune`

## Conclusion
The confidence gate helped: the tracker stopped being catastrophically destructive, but it still did not hold the quiet spot long enough. The next step is controller/authority tuning around the repeatable candidate, not more search breadth.

## Next Step
Tune the tracker handoff or authority balance around the repeatable `180 Hz` candidate and compare the result against the interleaved fixed-hold run.

## Notes
- The fixed-hold comparison showed the candidate itself can produce a better result than the predictive tracker on this geometry.
- The tracker gate is therefore a partial fix, not a full solution.
- Keep the quiet `0.04` source floor and the raw-scored candidate path as the baseline for further tuning.
