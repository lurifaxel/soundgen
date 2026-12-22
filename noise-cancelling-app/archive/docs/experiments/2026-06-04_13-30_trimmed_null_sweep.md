# Experiment: Trimmed null sweep

## Status
- `running`
- Start time: 2026-06-04:13-30-00
- End time: 

Approximate time spent on different stages in the experiment, e.g. diagnostics, waiting for phone GUI, etc. as seen in session transcripts.

- phase 1: 0 min 0 s

## Purpose
Check whether the current JBL/Mac/phone geometry can produce a real phone-measured null at `140 Hz` or `180 Hz` using the trimmed sweep defaults.

## Hypothesis
If the source and anti paths have enough authority, then one of the trimmed sweep candidates will produce a repeatable reduction at the phone mic while keeping the sweep bounded and quieter than the earlier version.

## Control
The deterministic phone prep flow, the fixed `JBL Flip 5` source device, the Mac anti device, and the phone as measurement-only.

## Variable
Trimmed sweep defaults: lower source amplitude, lower Mac output volume, fewer repeats, shorter settle/score windows, and raw capture only on key windows.

## Primary Metric
Best target-band reduction in dB at the phone mic for `140 Hz` and `180 Hz`.

## Stop Condition
Stop after one deterministic sweep and inspect the report. If the source-only baseline or Mac authority is clearly insufficient, stop early and treat geometry/authority as the blocker.

## Setup
- Device(s): Mac server + JBL Flip 5 + Android phone
- Signal type: low-frequency sine sweep at `140 Hz` and `180 Hz`
- Control path: deterministic phone testbed prep plus phone heartbeat
- Important parameters: trimmed sweep defaults from `scripts/run_phone_sine_null_sweep.py`
- Source settings: `JBL Flip 5`, `--source-amplitude 0.04`
- Anti-noise settings: `MacBook Pro Speakers`, `--mac-output-volume 70`
- Commit hash: `3a54ea2`
- Hardware check: confirm `adb`, the Android dev client, the phone heartbeat, and the Mac audio devices before starting the sweep

## Setup Command
`./.venv/bin/python scripts/run_phone_sine_null_sweep.py --source-output-device "JBL Flip 5" --anti-output-device "MacBook Pro Speakers"`

## Run Command
`./.venv/bin/python scripts/run_phone_sine_null_sweep.py --source-output-device "JBL Flip 5" --anti-output-device "MacBook Pro Speakers"`

## Procedure
1. Inspect the target UI/device state.
2. Create or update this note.
3. Run the trimmed sweep once.
4. Inspect the report for source stability, Mac authority, candidate sweep results, best retest, and artifacts.

## Expected Failure Mode
The source-only baseline is unstable, the Mac authority check is too weak, or the best sweep candidate does not beat the source baseline by a meaningful amount.

## Artifacts
- `runs/phone_sine_null_sweep/.../report.json`
- `runs/phone_sine_null_sweep/.../140hz/sweep_results.csv`
- `runs/phone_sine_null_sweep/.../180hz/sweep_results.csv`
- `runs/phone_sine_null_sweep/.../prep/.../phone_raw_audio/*.wav`
- `runs/phone_sine_null_sweep/.../prep/.../phone_raw_audio/*.json`

## Results
The trimmed sweep completed for both `140 Hz` and `180 Hz` and wrote raw-audio artifacts for the baseline, authority, and best-retest windows. `140 Hz` looked strong on the first sweep candidate (`-120.0 dBFS`, a large apparent reduction), but the best retest collapsed back to `-48.7759 dBFS`, so that candidate was not repeatable. `180 Hz` was the better behaved case: source-only stability passed, Mac authority passed, and the best candidate / best retest was `amp=0.03, phase=180°` with a repeatable `5.081 dB` reduction, which is close but still below the `6 dB` pass target.

## Decision
- `tune`

## Conclusion
The sweep now produces the right bounded evidence automatically, but the current JBL/Mac/phone geometry still does not clear the `6 dB` null threshold. The data points toward `180 Hz` as the better next direction, while `140 Hz` appears too fragile in this setup to trust without further geometry or authority changes.

## Next Step
Tighten the `180 Hz` search window or revisit geometry / Mac authority before spending more time on the `140 Hz` path.

## Notes
The sweep should stay quieter and shorter than the earlier version; do not use it as an upload diagnostic.
