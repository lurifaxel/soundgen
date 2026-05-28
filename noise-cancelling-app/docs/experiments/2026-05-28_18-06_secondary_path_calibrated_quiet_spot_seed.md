# Experiment: Secondary-path calibrated quiet-spot seed

Filename convention: `YYYY-MM-DD_HH-MM_<readable-slug>.md` in UTC, timestamp first.

## Status
- `planned`

## Purpose
Test whether a measured secondary-path IR can give the quiet-spot search a better first candidate than the current blind anti-tone seed.

## Hypothesis
If the quiet-spot search starts from a phase/amplitude seed derived from a measured secondary-path IR, then the phone-measured reduction will improve relative to the same search without calibration, because the initial anti-tone should align more closely with the current speaker-to-phone path.

## Control
The same JBL Flip 5, MacBook anti-noise speaker, Android phone mic, and telemetry-guided quiet-spot search flow without the calibration seed.

## Variable
Add `--secondary-path-ir` and `--secondary-path-report` so the search starts from a path-aware anti-tone seed.

## Primary Metric
Final 10-second hold reduction in dB at the phone mic, compared with source-only control.

## Stop Condition
Stop if the calibration does not improve the best candidate, or if it makes the search less stable or harder to trust.

## Setup
- Device(s): JBL Flip 5 source, MacBook anti-noise output, LG H870 Android phone mic
- Signal type: `140 Hz` tone search with phone telemetry guidance
- Control path: `adb reverse`, phone heartbeat on `http://127.0.0.1:8765`
- Important parameters: current geometry, source amplitude, anti amplitude/phase seed, telemetry-guided ranking
- Source settings: JBL volume at the current working demo level; `--source-amplitude 0.16`
- Anti-noise settings: MacBook Pro Speakers; anti-tone seeded from secondary-path calibration
- Commit hash: current working tree before the run
- Hardware check: verify the phone app is on `phone-noise-source`, mic meter is ready, JBL is connected, and the Mac sees the JBL and the MacBook anti-noise device before running

## Run Command
Expected command, after the calibration path is confirmed:

```bash
./.venv/bin/python scripts/run_phone_quiet_spot_search.py \
  --source-output-device 3 \
  --anti-output-device 2 \
  --server-url http://127.0.0.1:8765 \
  --source-frequency-hz 140 \
  --source-amplitude 0.16 \
  --search-frequencies-hz auto \
  --search-mode adaptive \
  --interleave-control \
  --secondary-path-ir runs/<timestamp>/secondary_path_ir.npy \
  --secondary-path-report runs/<timestamp>/secondary_path_report.json \
  --final-hold-sec 10 \
  --final-control-sec 10
```

## Procedure
1. Inspect the target UI/device state.
2. Create or update this note.
3. Verify the actual hardware in use, and do not assume a device chain from memory or prior runs.
4. Run the smallest meaningful test.
5. Repeat only if the result is surprising or borderline.

## Expected Failure Mode
The calibration seed does not improve the quiet spot, which would mean the current limitation is more about geometry or source authority than initial phase guess quality.

## Artifacts
- `runs/.../config.json`
- `runs/.../phone_mic_samples.jsonl`
- `runs/.../report.json`
- `runs/.../secondary_path_ir.npy`
- `runs/.../secondary_path_report.json`

## Results
Pending.

## Decision
- `repeat`

## Conclusion
Pending.

## Next Step
Run the calibration-seeded quiet-spot search and compare it to the previous telemetry-guided best candidate.

## Notes
This is additive to the existing diagnostics. The secondary-path probe is a prerequisite for this run, not a replacement for the phone and device-state checks.
