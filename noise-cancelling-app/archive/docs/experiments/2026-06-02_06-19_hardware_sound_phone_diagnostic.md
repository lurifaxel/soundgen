# Experiment: hardware sound phone diagnostic

## Status
- `done`
- Start time: 2026-06-02:06-19-00
- End time:   2026-06-02:06-23-01

## Purpose
Verify the current JBL / Mac / Android phone chain can still trigger a real tone and measure it at the phone mic before any new algorithm comparison.

## Hypothesis
If the JBL Flip 5 is the active Mac output and the Android phone app/server path is healthy, then the phone mic should see a real `140 Hz` source signal and show measurable anti-noise authority from the Mac speaker path.

## Control
The current working JBL / MacBook / LG_H870 chain from the last successful diagnostics.

## Variable
No algorithm change; only the device-routing and phone-mic diagnostic path.

## Primary Metric
Phone-measured `140 Hz` source level and source-vs-anti authority in dBFS / dB.

## Stop Condition
Stop if the phone cannot see a meaningful source tone or if the Mac anti path does not show measurable authority after confirming the correct active output device.

## Setup
- Device(s): MacBook Pro speakers / JBL Flip 5 source path, LG_H870 Android phone mic
- Signal type: single `140 Hz` tone
- Control path: Mac script talking to the phone server over HTTP, with `adb reverse` for the phone app/server path if needed
- Important parameters: source amplitude `0.16`, anti amplitudes `0.0,0.06,0.09`
- Source settings: JBL Flip 5 output, make sure the JBL is the active Mac output first
- Anti-noise settings: Mac output device `2`
- Commit hash: current working tree before this run
- Hardware check: explicitly confirm the active Mac output device and that the phone app/server path is connected before running

## Run Command
```bash
./.venv/bin/python scripts/run_phone_source_authority.py \
  --frequencies-hz 140 \
  --server-url http://127.0.0.1:8765 \
  --source-output-device 3 \
  --anti-output-device 2 \
  --source-amplitude 0.16 \
  --anti-amplitudes 0.0,0.06,0.09 \
  --settle-sec 0.8 \
  --score-sec 1.2 \
  --poll-sec 0.25 \
  --output-dir runs/phone_source_authority
```

## Procedure
1. Inspect the target UI/device state.
2. Create or update this note.
3. Verify the actual hardware in use, and do not assume a device chain from memory or prior runs.
4. Run the controlled audio diagnostic first.
5. Run the smallest meaningful test.
6. Repeat only if the result is surprising or borderline.

## Expected Failure Mode
The JBL is not selected as the active Mac output, or the phone path is stale, so the source tone measures at floor level and the diagnostic is not trustworthy.

## Artifacts
- `runs/phone_source_authority/.../config.json`
- `runs/phone_source_authority/.../phone_mic_samples.jsonl`
- `runs/phone_source_authority/.../report.json`

## Results
- The phone app was recovered to `com.anonymous.phonenoisesource/.MainActivity` with `connection_state=connected` and `audio_primed=true`.
- The controlled `140 Hz` diagnostic passed.
- Source-only at the phone mic measured `-33.53 dBFS`.
- Best Mac anti-only candidate measured `-35.99 dBFS`, so the anti path was only `2.46 dB` below the source at the phone mic.
- `all_have_authority=true` for the `140 Hz` test point.

## Decision
- `proceed`

## Conclusion
The JBL / Mac / Android chain is alive enough to proceed with the `140 Hz` calibration-seeded SPSA work.

## Next Step
Run the calibration-seeded SPSA `140 Hz` experiment on the live JBL/Mac/phone chain.

## Notes
This is a prerequisite diagnostic, not an algorithm comparison.
