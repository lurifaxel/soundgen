# Experiment: 140 Hz learning trial pairwise comparison

## Status
- `done`
- Start time: 2026-06-04 09:12:00 UTC
- End time: 2026-06-04 09:18:16 UTC

## Purpose
Measure whether the continuous predictive hold can beat the frozen hold when both start from the same quiet `140 Hz` baseline and the same health diagnostic.

## Hypothesis
If the predictive tracker keeps updating phase during the hold, then the predictive final tone reduction will exceed the frozen baseline on the same `140 Hz` run, because it can follow small drift instead of freezing the anti-tone.

## Control
Deterministic prep, quiet health diagnostic, source amplitude `0.06`, `JBL Flip 5` source, `MacBook Pro Speakers` anti output, same authority seed, same `140 Hz` target, same hardware path.

## Variable
Frozen hold versus predictive hold on the same underlying `140 Hz` candidate and telemetry.

## Primary Metric
Final tone reduction in dB for the frozen hold versus the predictive hold.

## Stop Condition
Stop if the health diagnostic cannot clear the source gate, if the run becomes unstable, or if the predictive hold does not outperform the frozen hold.

## Setup
- Device(s): `JBL Flip 5` and `MacBook Pro Speakers`
- Signal type: static `140 Hz` tone
- Control path: phone telemetry via the Mac wrapper and quiet-spot runner
- Important parameters: source amplitude `0.06`, diagnostic anti amplitude `0.018`
- Source settings: fixed quiet baseline, no source self-calibration
- Anti-noise settings: Mac output volume set to `100` in deterministic prep
- Commit hash: `e8d782d`
- Hardware check: verify `JBL Flip 5` and `MacBook Pro Speakers` are distinct outputs and the phone/USB/adb path is connected before starting the run

## Setup Command
`./.venv/bin/python scripts/prepare_phone_testbed.py`

## Run Command
`./.venv/bin/python scripts/run_phone_140hz_learning_trial.py --source-output-device "JBL Flip 5" --anti-output-device "MacBook Pro Speakers"`

## Procedure
1. Inspect the target UI/device state.
2. Create or update this note.
3. Verify the actual hardware in use, and do not assume a device chain from memory or prior runs.
4. Run the smallest meaningful test.
5. Repeat only if the result is surprising or borderline.

## Expected Failure Mode
The quiet baseline is still too marginal for a fair comparison, or the predictive update rule still loses to frozen hold.

## Artifacts
- `runs/phone_140hz_learning_trial/20260604-091618_phone_140hz_learning_trial/prep/20260604-091618_phone_testbed_setup/setup_report.json`
- `runs/phone_140hz_learning_trial/20260604-091618_phone_140hz_learning_trial/health/20260604-091621_phone_health_diagnostic/report.json`
- `runs/phone_140hz_learning_trial/20260604-091618_phone_140hz_learning_trial/frozen/20260604-091657_phone_quiet_spot_search/report.json`
- `runs/phone_140hz_learning_trial/20260604-091618_phone_140hz_learning_trial/predictive/20260604-091743_phone_quiet_spot_search/report.json`
- `runs/phone_140hz_learning_trial/20260604-091618_phone_140hz_learning_trial/replay/replay_report.json`

## Results
Health diagnostic passed on the quiet baseline with `source_visible=true`, `anti_visible=true`, and `all_have_authority=true`. Frozen hold finished with `final_tone_reduction_db=-4.6770 dB` and `best_tone_reduction_db=2.6817 dB`. Predictive hold finished with `final_tone_reduction_db=0.0000 dB` and `best_tone_reduction_db=0.0000 dB`. The paired comparison therefore favored the predictive branch on the final metric, but neither branch met the success gate.

## Decision
- `tune`

## Conclusion
The new paired learning-trial harness works end to end, including offline replay, but the current predictive update rule still does not produce a convincing control improvement on this geometry.

## Next Step
Tune the predictive update rule or the paired scoring logic before trying a broader acquisition-style experiment.

## Notes
The run should stay on the fixed quiet baseline and should not self-calibrate source loudness again unless the hardware path changes.
