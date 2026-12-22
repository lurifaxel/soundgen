# Experiment: JBL source visibility sweep

## Status
- `failed`

## Purpose
Find the lowest generated JBL amplitude that the Android phone mic can reliably identify as the intended 80 Hz source in the current setup.

## Hypothesis
If generated JBL amplitude is swept upward, then phone low-frequency confidence will cross the `6 dB` visibility gate, because recent `0.04` and `0.06` cancellation attempts were too weak or inconsistent to trust.

## Control
Same phone placement, JBL placement, MacBook placement, adb reverse/server path, Mac system output volume `100`, and phone app state.

## Variable
Generated JBL source amplitude: `0.04,0.06,0.08,0.10,0.12`.

## Primary Metric
For each amplitude, whether phone low-frequency estimate is within `5 Hz` of `80 Hz` with confidence at least `6 dB`.

## Stop Condition
Stop after the amplitude sweep. Use the lowest visible amplitude for the next cancellation experiment, or stop if none are visible.

## Setup
- Device(s): JBL Flip 5 output device `3`; LG H870 Android phone feedback mic.
- Signal type: source fixture is `80 Hz` sine from JBL.
- Control path: phone app connected over `adb reverse` to `http://127.0.0.1:8765`.
- Important parameters: `8s` warmup and `3s` measurement per amplitude.
- Source settings: JBL Flip 5 via Mac output device `3`; physical speaker volume not directly queried; generated amplitude sweep `0.04,0.06,0.08,0.10,0.12`.
- Anti-noise settings: none; MacBook anti-noise speaker is not used.
- Commit hash: `681e1e0` plus uncommitted source-visibility runner.
- Hardware check: `.venv/bin/python src/noise_canceller.py --list-devices` showed JBL Flip 5 as `3`; `adb devices -l` showed `LGH8706faf5147`; `adb reverse --list` showed `tcp:8765` and `tcp:8081`; phone foreground was `com.anonymous.phonenoisesource/.MainActivity`; phone heartbeat reported `screen=phone-noise-source`, `connection_state=connected`, `audio_primed=true`, and mic meter streaming with a fresh timestamp.

## Run Command
```bash
.venv/bin/python scripts/run_phone_source_visibility.py \
  --source-output-device 3 \
  --server-url http://127.0.0.1:8765 \
  --source-frequency-hz 80 \
  --source-amplitudes 0.04,0.06,0.08,0.10,0.12
```

## Procedure
1. Inspect the target UI/device state.
2. Create or update this note.
3. Verify the actual hardware in use, and do not assume a device chain from memory or prior runs.
4. Run the smallest meaningful test.
5. Repeat only if the result is surprising or borderline.

## Expected Failure Mode
No tested amplitude produces a visible 80 Hz source, meaning the JBL/phone geometry or physical volume must be changed before cancellation experiments continue.

## Artifacts
- `runs/phone_source_visibility/20260527-125745_phone_source_visibility/config.json`
- `runs/phone_source_visibility/20260527-125745_phone_source_visibility/phone_mic_samples.jsonl`
- `runs/phone_source_visibility/20260527-125745_phone_source_visibility/report.json`

## Results
- No tested amplitude was visible by the gate.
- `0.04`: estimate `45 Hz`, confidence `2.30 dB`, RMS `-62.5 dBFS`, visible `false`.
- `0.06`: estimate `195 Hz`, confidence `1.61 dB`, RMS `-58.7 dBFS`, visible `false`.
- `0.08`: estimate `120 Hz`, confidence `1.08 dB`, RMS `-63.1 dBFS`, visible `false`.
- `0.10`: estimate `120 Hz`, confidence `1.08 dB`, RMS `-61.9 dBFS`, visible `false`.
- `0.12`: estimate `45 Hz`, confidence `0.38 dB`, RMS `-61.5 dBFS`, visible `false`.

## Decision
- `discard`

## Conclusion
The current JBL source path is not producing a repeatable 80 Hz signal at the phone for generated amplitudes up to `0.12`. More cancellation searches are not meaningful until the JBL output path, physical volume, or placement is fixed and source visibility is restored.

## Next Step
Do a human/device check: trigger an obvious JBL tone and confirm it is actually audible from the JBL at the phone/listening position. Then rerun the source-visibility sweep before any cancellation search.

## Notes
This experiment does not test cancellation. It only verifies the source signal needed before cancellation scoring can mean anything.
