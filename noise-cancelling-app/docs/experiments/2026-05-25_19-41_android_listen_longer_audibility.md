# Experiment: Android listen test with longer tone for audibility

Filename convention: `YYYY-MM-DD_HH-MM_<readable-slug>.md` in UTC, timestamp first.

## Status
- `running`

## Purpose
See if a longer tone window is easier for a human to hear than the shorter listenable run.

## Hypothesis
If the tone lasts 20 seconds instead of 10 seconds, then the human listener will notice a sustained tone more clearly, because there is more time to settle on the sound instead of only hearing the start/stop transient.

## Control
- Same connected Android phone
- Same Mac server path via `adb reverse`
- Same `120 Hz` tone
- Same `0.2` amplitude
- Same wrong-state app launch behavior

## Variable
- Tone duration increases from 10 seconds to 20 seconds

## Primary Metric
- Human-observed audibility of the sustained tone

## Stop Condition
- Stop if the phone does not stay on the app screen
- Stop if the run falls back to launcher/dev UI
- Stop if the tone still sounds like only a snap

## Setup
- Device: Android `LG_H870`
- Signal type: `120 Hz` phone tone
- Control path: USB reverse to `http://127.0.0.1:8765`
- Important parameters: `--listen`, `tone_amplitude=0.2`, `tone_sec=20.0`
- Commit hash: `af4e16d`

## Run Command
```bash
.venv/bin/python scripts/run_phone_noise_lab_measurement.py --input-device 1 --listen --tone-sec 20 --public-base-url http://127.0.0.1:8765
```

## Procedure
1. Confirm the app is on the connected-but-stopped screen.
2. Start the Mac runner.
3. Listen for the longer tone window.
4. Compare by ear to the shorter `--listen` run.

## Expected Failure Mode
- The user still only hears a short snap.
- The longer window does not make the tone easier to identify.

## Artifacts
- `runs/phone_noise_lab/.../config.json`
- `runs/phone_noise_lab/.../phone_command_log.jsonl`
- `runs/phone_noise_lab/.../mic_recording.wav`
- `runs/phone_noise_lab/.../report.json`
- `runs/phone_noise_lab/.../phone_noise_lab_summary.svg`

## Results
- Run dir: `runs/phone_noise_lab/20260525-194158`
- `tone_mag_delta_db`: `5.650325557576764`
- `wideband_delta_db`: `-0.8291321785101005`
- Human observation: pending

## Decision
- pending

## Conclusion

## Next Step
- Compare this 20-second run by ear against the 10-second listenable runs.

## Notes
- Current app screen before the run: `Connected | Idle`, `Audio primed`, `Received stop command from Mac.`
