# Experiment: 180 Hz Raw Audio Hardware Validation

## Status
- `done`
- Start time: 2026-06-04 16:54:00
- End time:   2026-06-04 17:09:14

## Purpose
Verify on real hardware that the new raw-audio scoring path can compare control and candidate windows in a short 180 Hz predictive hold.

## Hypothesis
If the 180 Hz hold uses raw WAV scoring end to end, then the control and candidate measurements will stay distinct and the run will show whether the update rule improves the raw-audio metric.

## Control
Existing quiet-spot harness, same JBL/Mac/phone geometry, same bounded phone prep flow, and the same 180 Hz tone target.

## Variable
The raw-audio scoring path is enabled end to end for the short predictive hold.

## Primary Metric
Raw-audio tone-band reduction in dB between control and candidate windows.

## Stop Condition
Stop after one bounded run that records a clear control/candidate comparison and either shows improvement or a tight failure mode.

## Setup
- Device(s): JBL Flip 5 source, MacBook Pro Speakers anti-noise, Android phone mic
- Signal type: 180 Hz tone
- Control path: `scripts/run_phone_predictive_180hz.py`
- Important parameters: short hold window, raw-capture enabled, predictive tracking enabled
- Source settings: JBL Flip 5, source amplitude `0.06`
- Anti-noise settings: MacBook Pro Speakers, health anti amplitude `0.018`
- Commit hash: `cc269f3`
- Hardware check: verify Mac audio devices, `adb`, and phone heartbeat through deterministic prep before the experiment starts

## Setup Command
```bash
./.venv/bin/python scripts/run_phone_predictive_180hz.py \
  --source-output-device "JBL Flip 5" \
  --anti-output-device "MacBook Pro Speakers" \
  --source-amplitude 0.06 \
  --health-source-amplitude 0.06 \
  --health-anti-amplitude 0.018 \
  --run-health-diagnostic \
  --baseline-sec 0.5 \
  --score-sec 0.5 \
  --confirmation-candidates 1 \
  --confirmation-repeats 1 \
  --confirmation-score-sec 0.5 \
  --final-hold-sec 6 \
  --final-hold-segment-sec 6 \
  --final-hold-predictive-horizon-sec 0.15 \
  --final-hold-predictive-amplitude-step 0.0025
```

## Run Command
Same as setup command.

## Procedure
1. Inspect the target device state.
2. Create or update this note.
3. Run the deterministic phone testbed prep through the wrapper.
4. Run the short 180 Hz predictive hold with raw capture enabled.
5. Inspect the raw-audio comparison in the report.

## Expected Failure Mode
The hold still collapses to control, or the raw-capture path fails on hardware.

## Artifacts
- `runs/phone_predictive_180hz/.../report.json`
- `runs/phone_predictive_180hz/.../phone_mic_samples.jsonl`
- `runs/phone_predictive_180hz/.../phone_raw_audio/*.wav`
- `runs/phone_source_authority/.../report.json`

## Results
- First attempt with `--health-source-amplitude 0.06` failed the health gate because the source path was not visible enough.
- Second attempt with `--health-source-amplitude 0.12` completed the bounded `180 Hz` validation.
- The final raw-audio score came from the actual uploaded WAV under the phone testbed server run directory.
- Final report: `runs/phone_predictive_180hz/20260604-170914_phone_quiet_spot_search/report.json`
- `success_gate.ok = false`
- `reduction_db = -32.90351474494181`
- `tone_reduction_db = -32.90351474494181`
- `duration_sec = 6.0`
- `candidate_rms_max_dbfs = -33.03028956678255`
- `control_rms_max_dbfs = -54.3260317060379`
- `candidate_peak_max_dbfs = -27.17801567255873`
- Raw-audio artifact used for scoring:
  - `runs/phone_sine_null_sweep/20260604-112018_phone_sine_null_sweep/prep/20260604-112019_phone_testbed_setup/phone_raw_audio/raw_20260604-171008_a24caeeb_final_hold_predictive_180hz.wav`

## Decision
- `discard`

## Conclusion
The bounded `180 Hz` hardware run is now trustworthy enough to use, and it showed the predictive hold worsening the raw-audio metric instead of improving it.

## Next Step
Diagnose and tighten the `180 Hz` predictive controller using the now-trusted raw-audio hardware result.

## Notes
The raw-audio lookup bug was fixed before the successful rerun, so this report now points at the actual phone-server WAV artifact instead of the experiment directory.
