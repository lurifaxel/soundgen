# Experiment: Phone Mic Mode Tone Probe

## Status
- `completed`
- Start time: 2026-06-08:20-51-00
- End time: 2026-06-09:08-35-00

Approximate time spent on different stages in the experiment, e.g. diagnostics, waiting for phone GUI, etc. as seen in session transcripts.

- phase 1: phone readiness and first tone-probe wiring
- phase 2: source confirmation and white-screen readiness fixes
- phase 3: per-mode reset and final verification run

## Purpose
Measure how each Android mic source behaves on ambient room noise and on a controlled speaker tone.

## Hypothesis
If the explorer adds a controlled tone phase, then mic-mode ranking will better reflect ANC-relevant signal behavior, because ambient-only RMS is not enough.

## Control
The phone app, prep flow, and chosen mic source per mode stay the same.

## Variable
A tone phase is added after the ambient phase for each mic mode.

## Primary Metric
Tone delta at the phone microphone for each mic source.

## Stop Condition
Stop after one successful tone-enabled explorer run, or if the tone phase cannot be made deterministic without more harness work.

## Setup
- Device(s): Android phone, Mac, output speaker used for the tone probe
- Signal type: ambient room noise plus a controlled sine tone
- Control path: `scripts/prepare_phone_testbed.py` and `scripts/run_phone_mic_mode_explorer.py`
- Important parameters: `--capture-sec 0.5`, `--wait-sec 10`, `--sources default unprocessed mic`
- Source settings: use the explorer's requested mic source per mode and a controlled tone source amplitude
- Anti-noise settings: none
- Commit hash: pending
- Hardware check: phone heartbeat, mic meter, and tone source visibility will be verified before the tone phase starts

## Setup Command
`./.venv/bin/python scripts/prepare_phone_testbed.py`

## Run Command
`./.venv/bin/python scripts/run_phone_mic_mode_explorer.py --capture-sec 0.5 --wait-sec 10 --sources default unprocessed mic`

## Procedure
1. Inspect the target UI/device state.
2. Create or update this note.
3. Verify the actual hardware in use, and do not assume a device chain from memory or prior runs.
4. Run the smallest meaningful test.
5. Repeat only if the result is surprising or borderline.

## Expected Failure Mode
The tone phase still reports no tone delta because the probe is too timid or the app state does not keep the selected mic source active.

## Artifacts
- `runs/phone_mic_mode_explorer/20260609-082546_phone_mic_mode_explorer/report.json`
- `runs/phone_mic_mode_explorer/20260609-082546_phone_mic_mode_explorer/config.json`
- `runs/phone_mic_mode_explorer/20260609-082546_phone_mic_mode_explorer/phone_mic_samples.jsonl`

## Results
The final live rerun completed on the real device with all three requested modes and a clean reset between modes:

- `default` -> `default`, `Tone Δ = -11.6 dB`, `Status = OK`
- `unprocessed` -> `unprocessed`, `Tone Δ = 0.0 dB`, `Status = OK`
- `mic` -> `mic`, `Tone Δ = -32.8 dB`, `Status = OK`

The explorer now waits for the requested mic source to become active before tone scoring. The prep flow now also waits for the app to report `screen=phone-noise-source`, `connection_state=connected`, and `audio_primed=true`. Between modes, the explorer now sends an explicit mic-meter disable and waits for the server to acknowledge it.

Unit tests passed for the explorer, the phone noise lab server, and the prep flow.

## Decision
Keep the tone probe, but require app-ready confirmation and a clean mic-meter reset before scoring.

## Conclusion
The prior tone results were not trustworthy because the explorer could score before the requested mic source was confirmed. The white-screen symptom also showed that the prep gate was too weak. Both gaps are now closed in code. The reruns showed all three modes are actually selectable and stable across runs after a reset, but none beat `default` for tone pickup in this room.

## Next Step
Decide whether to keep exploring Android mic sources or stop at `default`, since the non-default modes were not better for tone pickup in this room.

## Notes
The earlier explorer runs showed real source switching. The missing pieces were a controlled tone measurement per source mode and a clean reset between modes. Both are now in place. The result does not support `unprocessed` or `mic` as better ambient-pickup modes in this room.
