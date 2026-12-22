# Experiment: Raw upload probe recovery

## Status
- `completed`
- Start time: 2026-06-05 14:05 UTC
- End time: 2026-06-05 14:05 UTC

## Purpose
Verify that the standalone raw-audio upload diagnostic can recover from the earlier no-buffer failure and actually upload a WAV artifact from the phone.

## Hypothesis
If the phone app is relaunched cleanly with the updated JS bundle, the mic callback should fire, the raw capture should accumulate samples, and the phone server should write matching WAV and JSON artifacts.

## Setup
- Phone/Mac prep: `./.venv/bin/python scripts/prepare_phone_testbed.py`
- Upload diagnostic: `./.venv/bin/python scripts/run_phone_raw_audio_upload_check.py --wait-sec 75`
- Mac output routed to `MacBook Pro Speakers`
- Mac volume: `100`

## Procedure
1. Force-stop the phone app so the next prep cycle launches a fresh bundle.
2. Prepare the phone testbed.
3. Arm a bounded raw capture on the phone.
4. Play a short `180 Hz` tone from the Mac while the raw capture remains armed.
5. Wait for the upload to complete and inspect the artifacts.

## Success Criteria
- The phone reports the matching raw capture as uploaded.
- The run writes both `.wav` and `.json` artifacts.
- The mic callback logs at least one buffer event.

## Artifacts
- `runs/phone_raw_audio_upload_check/20260605-140533_phone_raw_audio_upload_check/report.json`
- `runs/phone_sine_null_sweep/20260604-112018_phone_sine_null_sweep/prep/20260604-112019_phone_testbed_setup/phone_raw_audio/raw_20260605-140535_7a1a0b7b_upload_check_ambient.wav`
- `runs/phone_sine_null_sweep/20260604-112018_phone_sine_null_sweep/prep/20260604-112019_phone_testbed_setup/phone_raw_audio/raw_20260605-140535_7a1a0b7b_upload_check_ambient.json`
- `mobile/phone-noise-source/.expo/dev/logs/start.log`

## Results
- The raw capture armed successfully.
- The mic callback fired and logged `[mic-buffer]` events.
- The raw capture uploaded successfully with `sample_count = 4800`.
- The phone server wrote matching WAV and JSON artifacts.

## Conclusion
The raw-upload path is healthy again once the phone app is relaunched cleanly. The earlier failure was not a permanent capture limitation; it was a stale app/capture state that the fresh relaunch cleared.

## Next Step
Keep using the fresh-launch prep path before raw-audio diagnostics, and return to the `180 Hz` calibrated quiet-spot flow now that raw capture is working again.
