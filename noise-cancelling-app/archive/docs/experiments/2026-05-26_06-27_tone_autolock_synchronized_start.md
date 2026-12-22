# Experiment: tone auto-lock with synchronized startup

## Status
- `planned`

## Purpose
Test whether the new auto-lock controller can lock onto the actual phone tone when it starts before the tone window and waits long enough for the tone to appear.

## Hypothesis
If the tone-lock controller starts before the phone tone and its initial analysis window spans the tone onset, then it will lock onto the real phone tone instead of room hum, because the dominant peak will be measured during the actual signal window rather than silence.

## Control
- Same device pair, same placement, same phone tone source, same output routing.
- Existing fixed-frequency tone cancellation path remains the baseline.

## Variable
- Start the auto-lock controller before the phone tone begins and give it a long enough analysis window to include tone onset.

## Primary Metric
- `estimated_reduction_db`

## Stop Condition
- If the controller still locks to hum or misses the tone window, discard this startup strategy.

## Setup
- Device(s): LG_H870 phone source + Mac audio path
- Signal type: 1000 Hz phone tone
- Control path: `src/noise_canceller.py --mode tone_track`
- Important parameters: `tone_lock_analysis_sec` must cover the phone tone onset
- Commit hash: `da9c8ad`

## Run Command
```bash
.venv/bin/python src/noise_canceller.py \
  --mode tone_track \
  --input-device 1 \
  --output-device 2 \
  --freq 1000 \
  --duration 12 \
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
- The controller still locks to room hum or a stale tone because the analysis window does not actually cover the real phone-tone onset.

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
- If this works, repeat the same synchronized flow once to check repeatability.
- If it fails, add a stronger lock gate before trying another phone tone.

## Notes
- This is only useful if the controller starts before the phone tone begins.
