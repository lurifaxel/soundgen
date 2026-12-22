# Experiment: JBL phone mic 80 Hz baseline

## Status
- `done`

## Purpose
Measure whether the Android phone mic telemetry can clearly see an 80 Hz tone from the JBL Flip 5 before adding MacBook anti-noise.

## Hypothesis
If the JBL Flip 5 plays an 80 Hz sine tone, then phone mic RMS dBFS will rise by at least 3 dB during the tone, because the phone is near the listening point and the JBL is the external noise source.

## Control
No MacBook anti-noise. Same phone, same JBL speaker, same adb reverse path, same phone app screen.

## Variable
JBL Flip 5 emits an 80 Hz sine tone for 10 seconds.

## Primary Metric
`tone_vs_pre_rms_mean_delta_db` from phone mic telemetry.

## Stop Condition
Stop after one 2s pre / 10s tone / 2s post run. If the phone heartbeat or mic meter is missing, stop and fix runtime state before rerunning.

## Setup
- Device(s): JBL Flip 5 as Mac output device `3`; LG H870 Android phone as feedback mic.
- Signal type: 80 Hz sine from JBL, amplitude `0.16`.
- Control path: phone app connected over `adb reverse` to `http://127.0.0.1:8765`.
- Important parameters: `pre_sec=2`, `tone_sec=10`, `post_sec=2`, `sample_rate=44100`.
- Commit hash: `7dc5382` with dirty phone mic telemetry worktree changes.
- Hardware check: `.venv/bin/python src/noise_canceller.py --list-devices` showed JBL Flip 5 as device `3`; `adb devices -l` showed `LGH8706faf5147`; Android foreground was `com.anonymous.phonenoisesource/.MainActivity`; `/api/phone-heartbeat` reported `screen=phone-noise-source`, `connection_state=connected`, and mic meter active.

## Run Command
```bash
.venv/bin/python scripts/run_jbl_phone_mic_baseline.py \
  --output-device 3 \
  --server-url http://127.0.0.1:8765 \
  --frequency-hz 80 \
  --amplitude 0.16 \
  --pre-sec 2 \
  --tone-sec 10 \
  --post-sec 2
```

## Procedure
1. Inspect the target UI/device state.
2. Create or update this note.
3. Verify the actual hardware in use, and do not assume a device chain from memory or prior runs.
4. Run the smallest meaningful test.
5. Repeat only if the result is surprising or borderline.

## Expected Failure Mode
Phone mic RMS does not rise by at least 3 dB, which would mean the phone telemetry is too weak/noisy for low-frequency JBL feedback at this setup.

## Artifacts
- `runs/jbl_phone_mic_baseline/20260527-063340_80hz_jbl_phone_baseline/config.json`
- `runs/jbl_phone_mic_baseline/20260527-063340_80hz_jbl_phone_baseline/phone_mic_samples.jsonl`
- `runs/jbl_phone_mic_baseline/20260527-063340_80hz_jbl_phone_baseline/report.json`

## Results
Phone mic telemetry clearly saw the JBL 80 Hz tone:

- Pre RMS mean: `-60.8 dBFS`
- Tone RMS mean: `-23.2 dBFS`
- Tone-vs-pre RMS delta: `+37.6 dB`
- Tone RMS max: `-18.5 dBFS`
- Peak max during tone: `-15.2 dBFS`

The first post samples remained loud before falling back, so future scoring should ignore a short transition/settle period after changing or stopping tones.

## Decision
- `promote`

## Conclusion
The phone mic feedback path is usable for low-frequency JBL measurements at 80 Hz. The baseline signal is strong enough to support a slow amplitude/phase tuning experiment.

## Next Step
Run the first slow phase/amplitude search with JBL at 80 Hz, MacBook speakers as anti-noise, and phone mic RMS as the feedback metric. Score only after a settle delay.

## Notes
Phone mic values are dBFS: more negative means quieter; less negative means louder. The absolute value is not calibrated SPL.
