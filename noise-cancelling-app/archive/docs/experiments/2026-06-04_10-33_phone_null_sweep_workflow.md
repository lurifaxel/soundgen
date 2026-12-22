# Experiment: Phone Null Sweep Workflow

## Status
- `failed`
- Start time: 2026-06-04 10:33:59 UTC
- End time: 2026-06-04 10:38:43 UTC

## Purpose
Build a deterministic phone-measured sine null-sweep workflow with bounded raw-phone-audio capture, then use it to test whether the current JBL/Mac/phone geometry can produce a real target-band null at `140 Hz` and `180 Hz`.

## Hypothesis
If the phone captures raw mic audio during a fixed source-only baseline, a Mac-only authority scan, a gain/phase sweep, and a best-candidate retest, then we can score target-band reduction directly from the recorded waveform and decide whether `140 Hz`, `180 Hz`, or geometry fixes should come next.

## Control
Fixed JBL source amplitude, intentional Mac output volume from setup, deterministic phone/Mac prep, the same phone-measurement path, and the same current geometry for both target frequencies.

## Variable
Mac anti-noise gain and phase, plus the target frequency (`140 Hz` or `180 Hz`).

## Primary Metric
Target-band reduction in dB at the phone mic, computed from the captured raw phone waveform.

## Stop Condition
Stop when one bounded run produces source-only stability, Mac-only authority, gain/phase sweep results, best-candidate retest, raw audio artifacts, and a concise report for both `140 Hz` and `180 Hz`, or stop earlier if the authority check shows the setup cannot physically produce a usable null.

## Setup
- Device(s): JBL Flip 5, MacBook Pro Speakers, Android phone as measurement mic
- Signal type: fixed sine tone
- Control path: Mac wrapper plus phone mic telemetry and raw audio upload
- Important parameters: fixed source amplitude, intentional Mac system volume, gain/phase sweep grid
- Source settings: use the JBL Flip 5 listed by `--list-devices` and keep the generated source level fixed
- Anti-noise settings: use the MacBook Pro speakers, keep system output volume intentional, and sweep anti amplitude/phase
- Commit hash: `working tree`
- Hardware check: verify the source and anti output devices resolve to distinct physical outputs before the run

## Setup Command
`./.venv/bin/python scripts/prepare_phone_testbed.py --server-port 8766 --server-url http://127.0.0.1:8766 --public-base-url http://127.0.0.1:8766 --run-dir runs/phone_sine_null_sweep/<timestamp>/prep`

## Run Command
`./.venv/bin/python scripts/run_phone_sine_null_sweep.py --source-output-device "JBL Flip 5" --anti-output-device "MacBook Pro Speakers"`

## Procedure
1. Inspect the target UI/device state.
2. Create or update this note.
3. Verify the actual hardware in use, and do not assume device names from memory.
4. Run the deterministic prep step.
5. Collect source-only baseline, Mac-only authority, sweep, and best retest data with raw audio artifacts.

## Expected Failure Mode
The Mac anti-noise path is still too weak or too unstable at the phone mic to create a durable null in the target band.

## Artifacts
- `runs/phone_sine_null_sweep/20260604-103823_phone_sine_null_sweep/prep/20260604-103823_phone_testbed_setup/setup_report.json`
- `runs/phone_sine_null_sweep/20260604-103823_phone_sine_null_sweep/prep/20260604-103823_phone_testbed_setup/phone_server.log`
- `runs/phone_sine_null_sweep/20260604-103823_phone_sine_null_sweep/prep/20260604-103823_phone_testbed_setup/server_state.json`
- `runs/phone_sine_null_sweep/20260604-112833_phone_sine_null_sweep/report.json`
- `runs/phone_sine_null_sweep/20260604-112833_phone_sine_null_sweep/140hz/sweep_results.csv`
- `runs/phone_sine_null_sweep/20260604-112833_phone_sine_null_sweep/180hz/sweep_results.csv`

## Results
The new workflow script and raw-capture plumbing were implemented and compiled successfully, but the hardware run could not proceed because `adb` reported `no authorized devices/emulators found` during prep. The Mac output route and system volume were set correctly, the phone server started, and the prep preflight failed at the device/heartbeat stage before any baseline or sweep data could be collected. The runner now also fails fast before prep if no authorized `adb` device is present.

Later, after the phone was authorized, the deterministic prep step completed and the sweep ran through the 140 Hz and 180 Hz stages. Raw audio still timed out on the phone capture path, so the completed report has baseline and authority trials but no sweep trials yet; the latest completed run was therefore telemetry-only for scoring, with raw WAV artifacts still missing from the phone upload path.

## Decision
- `failed`

## Conclusion
The workflow is ready in code, but the actual phone sweep is blocked by missing authorized Android hardware. The next verification step is to reconnect the phone, accept the RSA prompt, and rerun the deterministic prep plus sweep; the runner now stops immediately when that condition is not met.

## Next Step
Finish the raw-audio upload fix, then rerun the null sweep so the band score can come from the captured waveform instead of the telemetry fallback.

## Notes
The raw audio capture path is intentionally bounded so the phone remains measurement-only and the artifacts are replayable later.
