# Experiment: Phone telemetry enhancement check

Filename convention: `YYYY-MM-DD_HH-MM_<readable-slug>.md` in UTC, timestamp first.

## Status
- `done`

## Purpose
Verify that the phone now streams richer low-frequency telemetry to the Mac without breaking the existing phone heartbeat path.

## Hypothesis
If the phone heartbeat includes dominant tone candidates, band magnitudes, clipping flags, and a stability score, then the Mac scripts can see more useful feedback from the same mic stream without any harness rewrite.

## Control
Current phone heartbeat path, existing mic meter enable/disable flow, same JBL/Mac/phone hardware chain.

## Variable
New low-frequency telemetry fields emitted by the phone app and echoed through the heartbeat.

## Primary Metric
Presence and shape of the new heartbeat telemetry fields:
- `low_frequency_estimate`
- `low_frequency_telemetry`
- dominant candidates
- band levels
- clipping / stability flags

## Stop Condition
Stop if the heartbeat does not expose the new fields, the phone app crashes, or the telemetry appears unstable enough to be unusable.

## Setup
- Device(s): MacBook Pro, Android LG phone, JBL Flip 5 when available
- Signal type: low-frequency microphone telemetry, no new source tone required for the initial check
- Control path: Mac `adb` / phone HTTP server / `phone_noise_lab_control.py`
- Important parameters: enable mic meter from code before reading heartbeat
- Source settings: keep existing JBL source settings unchanged for the check
- Anti-noise settings: keep existing Mac output settings unchanged for the check
- Commit hash: `533af9a`
- Hardware check: confirm the phone is on `phone-noise-source`, connected over the server URL, and the phone heartbeat is reachable before reading telemetry

## Run Command
```bash
./.venv/bin/python scripts/phone_noise_lab_control.py --server-url http://127.0.0.1:8765 --enable-mic-meter
```

## Procedure
1. Inspect the target UI/device state.
2. Create or update this note.
3. Enable the phone mic meter from the code path.
4. Read the heartbeat and confirm the new fields are present.
5. If the fields are present, record the exact shape and any examples.

## Expected Failure Mode
The phone heartbeat still only reports RMS/peak, or the new telemetry crashes the phone app.

## Artifacts
- `runs/phone_noise_lab_gui/telemetry_check/server_state.json`
- `runs/phone_noise_lab_gui/telemetry_check/phone_command_log.jsonl`

## Results
The first POST hit a stale server process and returned `HTTP 400`. After restarting `scripts/phone_noise_lab_server.py` with the current code, the command was accepted and the heartbeat updated.

The live heartbeat now includes:
- `low_frequency_estimate`
- `low_frequency_telemetry`
- `top_candidates`
- `band_levels`
- `clipping`
- `stability`

Example heartbeat state on the phone:
- dominant low-frequency candidate: `45 Hz`
- dominant magnitude: about `-74.1 dBFS`
- confidence: about `0.7 dB`
- clipping: `false`
- stability score: about `0.27`

## Decision
- `promote`

## Conclusion
The richer phone telemetry path works after restarting the stale server, and the Mac can read it through the existing heartbeat without a harness rewrite.

## Next Step
Use the new telemetry in the Mac-side experiment scripts and controller logic.

## Notes
This is additive telemetry work, not a GUI rewrite. Keep the phone controls intact.
