# Experiment: 180 Hz five dB prolonged hold

## Status
- `done`
- Start time: 2026-06-04:13-38-43
- End time: 2026-06-04:13-43-59

Approximate time spent on different stages in the experiment, e.g. diagnostics, waiting for phone GUI, etc. as seen in session transcripts.

- phase 1: 0 min 0 s

## Purpose
Check whether the current `180 Hz` best candidate can sustain about `5 dB` of phone-measured reduction for a prolonged hold in the existing JBL/Mac/phone geometry.

## Hypothesis
If the fixed `180 Hz` hold is stable enough, then the longer hold window will stay near the trimmed sweep result instead of collapsing toward control, because the geometry and Mac authority are already close to the target.

## Control
The same JBL Flip 5 source, MacBook Pro Speakers anti-noise path, phone measurement path, and the trimmed sweep seed candidate.

## Variable
The final hold duration is extended while keeping the search narrow and the hold candidate fixed or minimally adjusted.

## Primary Metric
Tone reduction in dB during the prolonged final hold, with success defined as roughly `5 dB` sustained across the full target window.

## Stop Condition
Stop after one prolonged hold run. If the reduction stays near `5 dB`, the fixed hold is good enough for now; if it decays, that is evidence that tracking logic is needed.

## Setup
- Device(s): Mac server + JBL Flip 5 + Android phone
- Signal type: `180 Hz` tone
- Control path: deterministic phone prep plus phone heartbeat
- Important parameters: `--source-frequency-hz 180`, `--source-amplitude 0.04`, `--search-frequencies-hz 180`, `--search-amplitudes 0.03`, `--search-phases-deg 180`, longer `final_hold_sec`
- Source settings: JBL Flip 5, fixed source amplitude from the trimmed sweep path
- Anti-noise settings: MacBook Pro Speakers, intentional Mac output volume already set by prep
- Commit hash: `3a54ea2`
- Hardware check: confirm `adb`, the Android dev client, the phone heartbeat, and the Mac audio devices before the hold starts

## Setup Command
`./.venv/bin/python scripts/run_phone_quiet_spot_search.py --source-output-device "JBL Flip 5" --anti-output-device "MacBook Pro Speakers" --source-frequency-hz 180 --source-amplitude 0.04 --skip-source-calibration --search-frequencies-hz 180 --search-amplitudes 0.03 --search-phases-deg 180 --confirmation-candidates 1 --confirmation-repeats 1 --confirmation-score-sec 1 --final-hold-sec 30 --final-hold-segment-sec 5 --final-hold-relock-rounds 0 --interleave-control`

## Run Command
`./.venv/bin/python scripts/run_phone_quiet_spot_search.py --source-output-device "JBL Flip 5" --anti-output-device "MacBook Pro Speakers" --source-frequency-hz 180 --source-amplitude 0.04 --skip-source-calibration --search-frequencies-hz 180 --search-amplitudes 0.03 --search-phases-deg 180 --confirmation-candidates 1 --confirmation-repeats 1 --confirmation-score-sec 1 --final-hold-sec 30 --final-hold-segment-sec 5 --final-hold-relock-rounds 0 --interleave-control`

## Procedure
1. Inspect the target UI/device state.
2. Create or update this note.
3. Run the narrow 180 Hz hold once.
4. Inspect the hold segments and compare them to the same-segment control windows.

## Expected Failure Mode
The 5 dB hold collapses over the long window or the control windows catch up to the candidate by the end of the hold.

## Artifacts
- `runs/phone_quiet_spot_search/20260604-134042_phone_quiet_spot_search/report.json`
- `runs/phone_quiet_spot_search/20260604-134042_phone_quiet_spot_search/config.json`
- `runs/phone_quiet_spot_search/20260604-134042_phone_quiet_spot_search/phone_mic_samples.jsonl`

## Results
The narrow `180 Hz` hold did not sustain the short-lived `5 dB` result over the full 30-second window. The final hold collapsed back to control-like behavior: the report’s final score was only `0.1903 dB` RMS reduction, with `-0.0394 dB` tone reduction, `segment_count = 6`, and `success_gate.ok = false`.

## Decision
- `stop`

## Conclusion
The fixed `180 Hz` hold is not stable enough on its own in the current JBL/Mac/phone geometry. The short trimmed-sweep null does not persist for a prolonged hold, so the next useful step is tracking logic rather than a longer fixed-hold search.

## Next Step
Implement or adapt tracking logic for the `180 Hz` hold, then retest whether it can preserve roughly `5 dB` over a longer window.

## Notes
Keep the search narrow. This is a hold-stability test, not another sweep.
