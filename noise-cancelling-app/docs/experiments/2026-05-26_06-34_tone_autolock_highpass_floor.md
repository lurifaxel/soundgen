# Experiment: tone auto-lock with a higher frequency floor

## Status
- `planned`

## Purpose
Prevent the auto-lock controller from grabbing low-frequency room hum so it can focus on the actual 1000 Hz phone tone.

## Hypothesis
If the lock floor is raised above the low-frequency ambient band, then the controller will stop locking to room hum and will instead lock to the 1000 Hz phone tone, because the candidate set no longer includes the false low-frequency peak.

## Control
- Same device pair, same placement, same phone source, same output routing.
- Same tail-window lock seed path.

## Variable
- Raise `tone_lock_min_hz`.

## Primary Metric
- `estimated_reduction_db`

## Stop Condition
- If the detected frequency still stays below the target tone band, discard this floor strategy.

## Setup
- Device(s): LG_H870 phone source + Mac audio path
- Signal type: 1000 Hz phone tone
- Control path: `src/noise_canceller.py --mode tone_track`
- Important parameters: `tone_lock_min_hz` should exclude low ambient peaks
- Commit hash: `da9c8ad`

## Run Command
```bash
.venv/bin/python src/noise_canceller.py \
  --mode tone_track \
  --input-device 1 \
  --output-device 2 \
  --freq 1000 \
  --duration 50 \
  --tone-lock-analysis-sec 25 \
  --tone-lock-min-hz 300 \
  --tone-lock-max-hz 2000 \
  --tone-online-window-sec 1.0 \
  --tone-online-tune
```

## Procedure
1. Inspect the target UI/device state.
2. Create or update this note.
3. Start the tone-lock controller first.
4. Start the phone tone runner with a 20-second lead-in.
5. Run the smallest meaningful test.
6. Repeat only if the result is surprising or borderline.

## Expected Failure Mode
- The controller still misses the target tone and either fails to lock or amplifies the residual.

## Artifacts
- `runs/.../report.json`
- `runs/.../mic_recording.wav`
- `runs/.../speaker_output.wav`
- `runs/.../tone_summary.svg`

## Results
- Pending

## Decision
- `pending`

## Conclusion
- Pending

## Next Step
- If the 1000 Hz lock works, repeat it once to confirm repeatability.
- If it fails, revisit the lock acquisition strategy rather than only tuning the floor.

## Notes
- This is intentionally biased toward the easier audible tone to validate the lock path first.
