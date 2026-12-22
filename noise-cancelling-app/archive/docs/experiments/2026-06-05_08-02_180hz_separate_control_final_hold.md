# Experiment: 180 Hz separate control final hold

## Status
- `planned`
- Start time: 2026-06-05:08-02-00
- End time: -

## Purpose
Measure the repeatable `180 Hz` candidate with a separate source-only control capture before the candidate hold, so the final comparison does not depend on the interleaved raw-capture shape.

## Hypothesis
If control is captured first and the candidate hold is captured separately, then the final report should contain complete raw WAV artifacts for both windows and a trustworthy candidate-vs-control comparison.

## Control
The fixed-hold candidate and the same `180 Hz` geometry, but with the final source-only control captured separately before the candidate hold.

## Variable
Use `--final-control-sec 10` and keep predictive tracking off during the final hold.

## Primary Metric
Raw `180 Hz` tone reduction at the phone mic during the final `10 s` candidate hold, compared against the separate final control capture.

## Stop Condition
Stop when the separate control and candidate captures both complete cleanly and we can trust the comparison, or when the hold still fails and we can document the next blocker.

## Setup
- Device(s): JBL Flip 5 source, MacBook Pro Speakers anti-noise, phone mic as measurement point
- Signal type: `180 Hz` tone
- Control path: `scripts/run_phone_quiet_spot_search.py`
- Important parameters: `--source-frequency-hz 180`, `--initial-anti-frequency-hz 180`, `--source-amplitude 0.04`, `--skip-source-calibration`, `--search-frequencies-hz 180`, `--seed-frequency-hz 180`, `--seed-amplitude 0.004167`, `--seed-phase-deg 28.247771`, `--search-amplitudes 0.004167`, `--search-phases-deg 28.247771`, `--score-raw-capture`, `--confirmation-candidates 1`, `--confirmation-repeats 5`, `--confirmation-score-sec 1`, `--final-control-sec 10`, `--final-hold-sec 10`, `--final-hold-segment-sec 10`, `--final-hold-relock-rounds 0`, `--final-hold-raw-capture`
- Source settings: JBL Flip 5, generated source level `0.04`
- Anti-noise settings: MacBook Pro Speakers, Mac system volume `100`
- Commit hash: current branch state before the separate-control rerun
- Hardware check: verify the prepared phone/Mac testbed is healthy before the rerun

## Setup Command
`./.venv/bin/python scripts/prepare_phone_testbed.py`

## Run Command
`./.venv/bin/python scripts/run_phone_quiet_spot_search.py --source-output-device "JBL Flip 5" --anti-output-device "MacBook Pro Speakers" --source-frequency-hz 180 --initial-anti-frequency-hz 180 --source-amplitude 0.04 --skip-source-calibration --search-frequencies-hz 180 --seed-frequency-hz 180 --seed-amplitude 0.004167 --seed-phase-deg 28.247771 --search-amplitudes 0.004167 --search-phases-deg 28.247771 --score-raw-capture --secondary-path-ir runs/mac_tone_benchmark/round_03/probe/20260602-084721/secondary_path_ir.npy --secondary-path-report runs/mac_tone_benchmark/round_03/probe/20260602-084721/secondary_path_report.json --confirmation-candidates 1 --confirmation-repeats 5 --confirmation-score-sec 1 --final-control-sec 10 --final-hold-sec 10 --final-hold-segment-sec 10 --final-hold-relock-rounds 0 --final-hold-raw-capture`

## Procedure
1. Inspect the target UI/device state.
2. Create or update this note.
3. Verify the actual hardware in use, and do not assume a device chain from memory or prior runs.
4. Use the bounded 0.1-second raw-capture window for the separate control and candidate final hold.
5. Run the smallest meaningful rerun.
6. Check that the raw WAV artifacts are complete before interpreting the hold result.

## Expected Failure Mode
The separate control still does not make the candidate hold trustworthy, which would mean the candidate or authority balance still needs work even with clean capture shape.
If the raw WAV capture still does not upload, the final-hold capture window or lifecycle still needs work even though the control/candidate comparison itself is valid.

## Artifacts
- `runs/phone_quiet_spot_search/.../report.json`
- `runs/phone_quiet_spot_search/.../phone_mic_samples.jsonl`
- `runs/phone_sine_null_sweep/.../phone_raw_audio/*.wav`

## Results
- The rerun did not reach the final hold comparison.
- Only the authority-calibration artifact was produced before the script stopped:
  - `runs/phone_quiet_spot_search/20260605-080230_phone_quiet_spot_search/authority_calibration/20260605-080231_phone_source_authority/report.json`
- That report showed `all_have_authority: true`, but the raw tone fields were still effectively unmeasured during the calibration window, so the separate-control comparison never started.
- The raw-capture path is now being hardened with a buffer-driven upload fallback and an explicit upload deadline in phone status, because the quiet-spot hold can outlive a timer-only trigger.

## Decision
- `repeat`

## Conclusion
The separate-control approach is still the right shape, but the current rerun did not make it past calibration, so the next step is to make the calibration window itself reliable enough to produce the final control/candidate comparison.

## Next Step
Rerun the fixed `180 Hz` candidate with the bounded separate final control capture and compare the result against the predictive run.
If the 10-second hold still does not produce raw WAV artifacts, run a 1-second lifecycle debug on the same code path to isolate whether the raw-capture upload itself is healthy.
If the buffer-driven upload fallback still does not complete the capture, isolate the phone app raw-capture lifecycle from the hold logic and test it with the separate upload diagnostic path.
