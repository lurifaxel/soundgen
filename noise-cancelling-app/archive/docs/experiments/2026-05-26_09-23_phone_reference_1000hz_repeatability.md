# Experiment: phone-reference 1000 Hz repeatability

## Status
- `blocked`

## Hardware Check
- This attempt was run on the Raspberry Pi host, not on the MacBook that is actually connected to the phone/audio chain for this experiment.
- No phone was connected to this host, so the run could not represent the intended hardware setup.

## Purpose
Check whether the phone-reference feedforward controller can reproduce the already-successful 1000 Hz tone result on another run without any simulation or synthetic sweep.

## Hypothesis
If the controller starts first and waits for the live `play_tone` command, then a repeat 1000 Hz run will again clear 6 dB reduction and stay in the same general operating range as the prior successful run.

## Control
- Same LG_H870 phone
- Same Mac audio path and output device
- Same controller mode (`phone_reference`)
- Same connect/prime flow on the phone app
- Same tone frequency (`1000 Hz`)

## Variable
- Run repetition / fresh live hardware execution

## Primary Metric
- `estimated_reduction_db`

## Stop Condition
- If the repeat run falls well below 6 dB, treat the 1000 Hz result as not yet repeatable.

## Setup
- Device(s): LG_H870 phone source + Mac audio path
- Signal type: phone-generated 1000 Hz tone reference
- Control path: `src/noise_canceller.py --mode phone_reference`
- Important parameters: `--phone-server-url http://127.0.0.1:8765`
- Commit hash: `373b868`

## Run Command
```bash
.venv/bin/python src/noise_canceller.py \
  --mode phone_reference \
  --input-device 1 \
  --output-device 2 \
  --phone-server-url http://127.0.0.1:8765
```

## Procedure
1. Inspect target UI/device state.
2. Update this note with the run start time and intent.
3. Start the reference controller first so it waits on the phone server.
4. Start the phone tone runner with 1000 Hz.
5. Run the smallest meaningful test.
6. Record results and artifact paths here.

## Artifacts
- `runs/.../config.json`
- `runs/.../phone_command_log.jsonl`
- `runs/.../mic_recording.wav`
- `runs/.../report.json`
- `runs/.../phone_noise_lab_summary.svg`

## Results
- Attempted run command:
  - `LD_LIBRARY_PATH=/tmp/portaudio-shim:/opt/Wolfram/WolframEngine/14.2/SystemFiles/Libraries/Linux-ARM64 /home/paj/.openclaw/workspace/projects/soundgen/noise-cancelling-app/.venv/bin/python scripts/run_phone_noise_lab_measurement.py --input-device 1 --public-base-url http://127.0.0.1:8765 --frequency-hz 1000 --tone-amplitude 0.2`
- Environment fixes applied:
  - created local venv at `noise-cancelling-app/.venv`
  - installed `numpy`, `scipy`, `sounddevice`, `pytest`
  - added temporary PortAudio shim via `/tmp/portaudio-shim`
- Hard blocker encountered:
  - `sounddevice.PortAudioError: Error querying device 1`
  - `sd.query_devices()` did not return usable device output in this environment
  - wrong machine for the experiment hardware chain, so the required phone-connected Mac setup was not present
- Therefore no valid repeatability measurement was captured on this host.

## Decision
- `blocked`

## Conclusion
The repeatability check could not be completed on the current host because the audio device layer is not exposing a usable input/output device for PortAudio. The earlier successful hardware result remains documented, but I could not reproduce it here.

## Next Step
- Re-run this on the actual audio host with working PortAudio device enumeration, or provide the correct device indices for this machine.
