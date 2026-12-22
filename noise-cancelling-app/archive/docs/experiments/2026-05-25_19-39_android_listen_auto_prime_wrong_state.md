# Experiment: Android listen test with auto prime from wrong state

Filename convention: `YYYY-MM-DD_HH-MM_<readable-slug>.md` in UTC, timestamp first.

## Status
- `running`

## Purpose
Check that the human-listening Android flow still works when the app starts in the wrong state and audio priming happens automatically.

## Hypothesis
If the app launches in the wrong state but auto-primes audio on its own, then the listenable 10-second tone run will still complete without a manual `Prime audio` tap.

## Control
- Same connected Android phone
- Same Mac server path via `adb reverse`
- Same `120 Hz` tone
- Same `0.2` amplitude
- Same `--listen` timing

## Variable
- Phone vibration mode is now off

## Primary Metric
- Human-observable audible tone during the `--listen` run

## Stop Condition
- Stop if the phone stays on the launcher/dev screen
- Stop if the app cannot reach the app screen
- Stop if auto-prime fails and the run cannot proceed

## Setup
- Device: Android `LG_H870`
- Signal type: `120 Hz` phone tone
- Control path: USB reverse to `http://127.0.0.1:8765`
- Important parameters: `--listen`, `tone_amplitude=0.2`, `tone_sec=10.0`
- Commit hash: `af4e16d`

## Run Command
```bash
.venv/bin/python scripts/run_phone_noise_lab_measurement.py --input-device 1 --listen --public-base-url http://127.0.0.1:8765
```

## Procedure
1. Inspect the phone UI.
2. Leave the app in the wrong-state launch if possible.
3. Start the Mac runner.
4. Confirm the phone recovers without manual `Prime audio`.
5. Listen for the tone during the 10-second window.

## Expected Failure Mode
- The app stays in the launcher or redbox.
- The run needs a manual prime tap.
- The tone is only a snap again instead of a sustained audible tone.

## Artifacts
- `runs/phone_noise_lab/.../config.json`
- `runs/phone_noise_lab/.../phone_command_log.jsonl`
- `runs/phone_noise_lab/.../mic_recording.wav`
- `runs/phone_noise_lab/.../report.json`
- `runs/phone_noise_lab/.../phone_noise_lab_summary.svg`

## Results
- Run dir: `runs/phone_noise_lab/20260525-194011`
- `tone_mag_delta_db`: `24.641857385381464`
- `wideband_delta_db`: `0.9514095438649264`
- Human observation: still mostly a short snap, not a clearly sustained tone

## Decision
- `tune`

## Conclusion
- Auto priming still works from the wrong-state launch.
- Turning vibration mode off did not make the tone obviously easier to hear.

## Next Step
- Try a longer or louder listenable run if the goal is human audibility, or keep using this run style for machine validation.

## Notes
- Current screen before the run: app screen with `Disconnected | Idle`, `Audio primed automatically`, and `fetch failed: java.net.SocketException: Connection reset`.
