# Experiment: phone PCM lifecycle harness fix

## Status
- `running`
- Start time: 2026-06-17:15-43-47
- End time:   TBD

Approximate time spent on different stages in the experiment.

- code inspection: in progress
- lifecycle patch: pending
- software verification: pending
- phone smoke: pending

## Purpose
Make the phone PCM smoke measure live device audio instead of remount artifacts.

## Hypothesis
If the mic meter stays mounted, source changes and raw captures should stop restarting native capture.

## Control
Keep the existing PCM module, server endpoints, source list, and silence floor.

## Variable
Change JS lifecycle behavior and add an app marker gate.

## Primary Metric
`voice_communication` uploads a WAV with nonzero samples and RMS above the silence floor.

## Stop Condition
Stop after one passing single-source smoke and one five-source report, or after an abort criterion triggers.

## Setup
- Device: not verified this turn yet.
- Signal type: ambient phone mic PCM capture.
- Control path: `scripts/run_pcm_mic_source_smoke.py`.
- Important parameters: 48 kHz, mono, int16, 0.02 s target capture.
- Source settings: no JBL source tone.
- Anti-noise settings: no anti-noise.
- Commit hash: `8b4cb50`.
- Hardware check: pending before the phone run.

## Setup Command
`./.venv/bin/python scripts/prepare_phone_testbed.py --restart-phone-server --server-url http://127.0.0.1:8765 --public-base-url http://127.0.0.1:8765 --run-dir runs/phone_pcm_lifecycle_prep --mac-output "MacBook Pro Speakers"`

## Run Command
Single-source gate:

`./.venv/bin/python scripts/run_pcm_mic_source_smoke.py --skip-prep --output-dir runs/phone_pcm_lifecycle_voice_communication --reset-phone --sources voice_communication`

Five-source gate:

`./.venv/bin/python scripts/run_pcm_mic_source_smoke.py --skip-prep --output-dir runs/phone_pcm_lifecycle_five_source --reset-phone`

## Procedure
1. Inspect the target UI and device state.
2. Create or update this note.
3. Verify the actual hardware in use.
4. Run the smallest meaningful test.
5. Repeat only if the result is surprising or borderline.

## Expected Failure Mode
The phone still uploads zero samples or silent WAV data after a clean reinstall.

## Artifacts
- `runs/phone_pcm_lifecycle_prep/.../setup_report.json`
- `runs/phone_pcm_lifecycle_voice_communication/.../report.json`
- `runs/phone_pcm_lifecycle_five_source/.../report.json`
- `runs/.../phone_raw_audio/*.wav`
- `runs/.../phone_raw_audio/*.json`

## Results
Pending.

## Decision
- `tune`

## Conclusion
Pending.

## Next Step
Patch the app lifecycle and marker gate, then run software verification.

## Notes
- Root `package-lock.json` is untracked before this work.
- Hardware smoke needs prerequisite verification before any phone run.
