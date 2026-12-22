# Experiment: tone auto-lock from the tail of the wait window

## Status
- `planned`

## Purpose
Make the tone-lock controller ignore the stale silence at the front of the wait window and lock from the most recent mic data instead.

## Hypothesis
If the controller estimates the dominant tone from the tail of the prelock buffer instead of the entire buffer, then it will lock onto the actual phone tone instead of low-frequency room hum, because the lock seed comes from the most recent signal window.

## Control
- Same phone, same Mac, same tone source, same output routing.
- Same auto-lock path, only the lock window changes.

## Variable
- Use the recent tail of the prelock buffer as the lock seed.

## Primary Metric
- `estimated_reduction_db`

## Stop Condition
- If the detected frequency is still not the phone tone or the reduction stays weak, discard this lock-window strategy.

## Setup
- Device(s): LG_H870 phone source + Mac audio path
- Signal type: 1000 Hz phone tone
- Control path: `src/noise_canceller.py --mode tone_track`
- Important parameters: `tone_lock_analysis_sec` long enough to span tone onset; lock seed from the tail window
- Commit hash: `da9c8ad`

## Run Command
```bash
.venv/bin/python src/noise_canceller.py \
  --mode tone_track \
  --input-device 1 \
  --output-device 2 \
  --freq 1000 \
  --duration 50 \
  --tone-lock-analysis-sec 22 \
  --tone-lock-min-hz 80 \
  --tone-lock-max-hz 2000 \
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
- The lock still drifts to a non-target tone even though the tail window contains the phone tone.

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
- If this works, repeat once to check repeatability.
- If it fails, tighten the lock gate or use a stronger tone-specific selection heuristic.

## Notes
- This is a small algorithmic change, not a new controller family.
