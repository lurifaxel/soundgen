# Experiment: refresh secondary-path IR at current placement

Filename convention: `YYYY-MM-DD_HH-MM_<readable-slug>.md` in UTC, timestamp first.

## Status
- `done`

## Purpose
Refresh the acoustic secondary-path impulse response at the current phone/Mac placement so the feedforward controller can use a calibration that matches the actual setup now.

## Hypothesis
If we capture a fresh secondary-path IR at the current placement, then the feedforward controller will have a more accurate path model for the rerun, because the current probe is more likely to match the present acoustic geometry than the older artifact.

## Control
- Same LG_H870 phone
- Same Mac audio path and output device
- Same physical placement

## Variable
- Refresh the secondary-path IR artifact

## Primary Metric
- `peak_strength` from the probe report

## Stop Condition
- If the probe fails to produce a usable IR artifact, do not use it in the feedforward rerun.

## Setup
- Device(s): LG_H870 phone source + Mac audio path
- Signal type: secondary-path chirp or noise probe
- Control path: `src/noise_canceller.py --mode secondary_path_probe`
- Important parameters: `--input-device 1`, `--output-device 2`
- Commit hash: `f0eb1ee`

## Run Command
```bash
.venv/bin/python src/noise_canceller.py \
  --mode secondary_path_probe \
  --input-device 1 \
  --output-device 2 \
  --secondary-path-probe-type chirp \
  --secondary-path-probe-duration 1.5 \
  --secondary-path-probe-amplitude 0.08
```

## Procedure
1. Inspect the target UI/device state.
2. Create or update this note.
3. Run the smallest meaningful probe.
4. Save the resulting `secondary_path_ir.npy`.
5. Use the new IR for the next feedforward rerun if the probe is usable.

## Expected Failure Mode
- The probe may succeed technically but still capture a poor or stale enough path model that the feedforward rerun gains little.

## Artifacts
- `runs/.../secondary_path_ir.npy`
- `runs/.../secondary_path_report.json`
- `runs/.../secondary_path_summary.svg`

## Results
- `peak_strength`: `0.021130025386810303`
- `confidence`: `35.42610710811835`
- `latency_samples`: `6773.0`
- Fresh IR path: `runs/20260526-090237/secondary_path_ir.npy`

## Decision
- `promote`

## Conclusion
- The refreshed secondary-path IR is materially stronger than the older artifact and is the one used in the final feedforward rerun.

## Next Step
- Use this fresh IR for future path-aware experiments if needed.

## Notes
- This is a calibration step, not the main objective.
- If the IR looks weak, do not trust it for the rerun.
