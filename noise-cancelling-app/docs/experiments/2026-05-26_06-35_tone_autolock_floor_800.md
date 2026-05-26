# Experiment: tone auto-lock with an 800 Hz floor

## Status
- `planned`

## Purpose
Push the auto-lock controller far enough above the low-frequency false peaks that it has to choose the actual 1000 Hz phone tone.

## Hypothesis
If the lock floor is raised to 800 Hz, then the controller will stop settling on the ~300 Hz false peak and will lock closer to the 1000 Hz tone, because the candidate set now excludes the weaker lower-frequency attractor.

## Control
- Same device pair, same placement, same phone source, same output routing.
- Same tail-window lock seed path.

## Variable
- Raise `tone_lock_min_hz` from 300 Hz to 800 Hz.

## Primary Metric
- `estimated_reduction_db`

## Stop Condition
- If the detected frequency still does not move into the tone band or the reduction remains weak, discard this floor strategy.

## Setup
- Device(s): LG_H870 phone source + Mac audio path
- Signal type: 1000 Hz phone tone
- Control path: `src/noise_canceller.py --mode tone_track`
- Important parameters: `tone_lock_min_hz=800`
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
  --tone-lock-min-hz 800 \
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
- The controller still chooses a non-target frequency or the reduction remains under the useful threshold.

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
- If the 1000 Hz lock works, repeat it once to check repeatability.
- If it fails, stop tuning the floor and revisit the lock strategy.

## Notes
- This is a diagnostic bias to understand whether the estimator can be steered away from a false lower-frequency attractor.
