# Experiment: adaptive tone auto-lock cancellation

## Status
- `failed`

## Purpose
Make tone cancellation work on whatever narrowband phone tone is present without manually pinning the frequency for each run.

## Hypothesis
If the controller estimates the dominant tone from the mic and locks cancellation to that frequency automatically, then `estimated_reduction_db` will stay positive and the tone should remain audible/reducible across different phone tones, because the controller is no longer fixed to one configured frequency.

## Control
- Existing fixed-frequency tone cancellation path.
- Same device pair, same placement, same output routing.

## Variable
- Replace manual tone frequency selection with auto-lock frequency estimation.

## Primary Metric
- `estimated_reduction_db`

## Stop Condition
- If the estimated frequency is unstable, or the run amplifies the tone, discard the idea.

## Setup
- Device(s): LG_H870 phone source + Mac audio path
- Signal type: narrowband tone
- Control path: current Mac tone cancellation CLI
- Important parameters: tone frequency should be inferred, not manually entered
- Commit hash: `da9c8ad`

## Run Command
```bash
.venv/bin/python src/noise_canceller.py \
  --mode tone_track \
  --input-device 1 \
  --output-device 2 \
  --freq 1000 \
  --duration 10 \
  --tone-lock-analysis-sec 0.75 \
  --tone-online-tune
```

## Procedure
1. Inspect the target UI/device state.
2. Create or update this note.
3. Run the smallest meaningful test.
4. Repeat only if the result is surprising or borderline.

## Expected Failure Mode
- The dominant peak is too weak or too broad, so the auto-lock jumps or chases the wrong frequency.

## Artifacts
- `runs/.../report.json`
- `runs/.../mic_recording.wav`
- `runs/.../speaker_output.wav`
- `runs/.../tone_summary.svg`

## Results
- First live run started too late and locked to a ~61 Hz room-hum peak instead of the phone tone.
- `detected_frequency_hz`: `60.93`
- `estimated_reduction_db`: `-2.68 dB`
- Second live run still missed the actual tone window and locked around `108 Hz`.
- `detected_frequency_hz`: `107.87`
- `estimated_reduction_db`: `0.94 dB`

## Decision
- `tune`

## Conclusion
- The auto-lock estimator works, but it only helps if the tone is actually present in the analysis window.
- If the controller starts on silence, it will happily lock to room hum instead of the phone tone.

## Next Step
- Integrate the tone-lock controller with the phone-tone runner so the analysis window starts while the phone tone is already playing, or add a stronger lock gate that rejects hum when the target tone is absent.

## Notes
- This should be judged by both mic metrics and whether the tone remains usable across runs without manual frequency babysitting.
