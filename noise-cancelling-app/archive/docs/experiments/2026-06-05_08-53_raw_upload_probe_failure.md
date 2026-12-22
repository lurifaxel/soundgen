# Experiment: Raw upload probe failure

## Status
- `completed`
- Start time: 2026-06-05 08:53 UTC
- End time: 2026-06-05 08:56 UTC

## Purpose
Check whether the standalone raw-audio upload diagnostic can produce a real WAV artifact when the phone is armed and the Mac plays a short bounded tone.

## Hypothesis
If the raw capture path is healthy, then a short external tone should trigger mic buffers, upload a WAV, and write a matching JSON artifact.

## Setup
- Phone/Mac prep: `./.venv/bin/python scripts/prepare_phone_testbed.py`
- Upload diagnostic: `./.venv/bin/python scripts/run_phone_raw_audio_upload_check.py --capture-sec 0.1 --wait-sec 75 --tone-amplitude 0.15`
- Mac output routed to `MacBook Pro Speakers`
- Mac volume: `100`

## Procedure
1. Prepare the phone testbed.
2. Arm a bounded raw capture on the phone.
3. Play a short `180 Hz` tone from the Mac while the raw capture remains armed.
4. Wait for the upload to complete and inspect the artifacts.

## Success Criteria
- The phone reports the matching raw capture as uploaded.
- The run writes both `.wav` and `.json` artifacts.
- The mic callback logs at least one buffer event.

## Artifacts
- `runs/phone_raw_audio_upload_check/20260605-085535_phone_raw_audio_upload_check/report.json`
- `mobile/phone-noise-source/.expo/dev/logs/start.log`

## Results
- The raw capture armed successfully.
- The Mac tone played successfully.
- The phone never logged a mic buffer event.
- The raw capture remained at `sample_count = 0`.
- No WAV or JSON artifact was written for the new capture.

## Conclusion
The silent upload diagnostic was not sufficient, and even a louder Mac-side tone did not wake the capture path in this setup. The current blocker is below the raw-capture upload logic: the mic callback itself is not firing during this diagnostic path.

## Next Step
Investigate the microphone stream lifecycle in the phone app or switch to a different capture probe that is known to produce buffers in this geometry.
