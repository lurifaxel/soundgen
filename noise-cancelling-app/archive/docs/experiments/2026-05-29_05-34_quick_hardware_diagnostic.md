# Experiment: Quick hardware diagnostic

Filename convention: `YYYY-MM-DD_HH-MM_<readable-slug>.md` in UTC, timestamp first.

## Status
- `done`

## Purpose
Check that the current JBL Flip 5 source, MacBook anti-noise speaker, and Android phone feedback path are all working together.

## Hypothesis
If the hardware chain is healthy, then the phone heartbeat will stay connected and the source-authority sweep will show measurable JBL source and Mac anti-noise levels at the phone mic.

## Control
Current JBL placement, MacBook placement, phone placement, and the existing `adb reverse`/phone-server path.

## Variable
Run a single-frequency authority sweep at `140 Hz` with the JBL source and Mac anti-noise amplitudes that have been working as diagnostics.

## Primary Metric
Whether the phone can see both source-only and anti-only levels at `140 Hz`, with the Mac anti-noise within a plausible range of the source at the phone mic.

## Stop Condition
Stop after the authority sweep.

## Setup
- Device(s): JBL Flip 5 source, MacBook anti-noise output, LG H870 Android phone mic
- Signal type: `140 Hz` sine
- Control path: phone heartbeat on `http://127.0.0.1:8765`
- Important parameters: current geometry, source amplitude `0.16`, anti amplitudes `0.03,0.06,0.09`
- Source settings: JBL output device `3`
- Anti-noise settings: MacBook Pro Speakers output device `2`
- Commit hash: current working tree before the run
- Hardware check: confirm the phone heartbeat is connected and the Mac audio device list still includes the JBL and MacBook speakers

## Run Command
```bash
./.venv/bin/python scripts/run_phone_source_authority.py \
  --source-output-device 3 \
  --anti-output-device 2 \
  --server-url http://127.0.0.1:8765 \
  --frequencies-hz 140 \
  --source-amplitude 0.16 \
  --anti-amplitudes 0.03,0.06,0.09
```

## Procedure
1. Inspect the target UI/device state.
2. Create or update this note.
3. Verify the actual hardware in use, and do not assume a device chain from memory or prior runs.
4. Run the smallest meaningful test.
5. Repeat only if the result is surprising or borderline.

## Expected Failure Mode
The Mac anti-noise path is too weak at the phone mic or the phone heartbeat is stale, which would mean the chain needs recovery before a real SPSA experiment.

## Artifacts
- `runs/phone_source_authority/.../config.json`
- `runs/phone_source_authority/.../phone_mic_samples.jsonl`
- `runs/phone_source_authority/.../report.json`

## Results
The quick diagnostic passed after recovering the phone app state and re-enabling the mic meter.

What happened:
- the phone heartbeat was initially stale/unknown after the server restart
- `adb` was available only via the Android SDK path, not shell `PATH`
- restoring `adb reverse tcp:8765 tcp:8765` and `adb reverse tcp:8081 tcp:8081` brought the app back into a connected state
- the mic meter had been disabled while the phone app stabilized, so it had to be re-enabled before the telemetry became live
- once live, the phone heartbeat updated and the mic meter streamed fresh data again

Final authority sweep result at `140 Hz`:
- JBL source at the phone mic: `-23.97 dBFS`
- best Mac anti-only at the phone mic: `-25.33 dBFS`
- anti-vs-source: `-1.36 dB`
- `all_have_authority=true`

Interpretation:
- the JBL, MacBook, and Android phone chain is working again
- the Mac anti-noise path has plausible authority at `140 Hz`
- the current live setup is good enough to proceed with SPSA work

## Decision
- `promote`

## Conclusion
The hardware chain is healthy enough for the SPSA phase now that the phone app is connected, `adb reverse` is restored on both `8765` and `8081`, and the mic meter is streaming again.

## Next Step
Update the current understanding and proceed to the calibration-seeded SPSA work.

## Notes
The current shell still does not have `adb` on `PATH`, but the Android SDK `adb` binary works when called directly.
