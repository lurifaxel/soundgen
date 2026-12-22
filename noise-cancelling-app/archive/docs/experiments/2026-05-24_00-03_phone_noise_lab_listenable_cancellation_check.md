# Experiment: Phone noise lab listenable cancellation check

## Status
- `done`

## Purpose
Make the cancellation result long enough that a human can hear the difference without relying only on summary numbers.

## Hypothesis
If the current cancellation path is real, then a longer 120 Hz run at the better placement should make the phone-only baseline and the anti-tone run easier to compare by ear.

## Setup
- Phone: Android dev build of `mobile/phone-noise-source`
- Mac: Python measurement runner
- Control path: `adb reverse tcp:8765 tcp:8765`
- Default URL: `http://127.0.0.1:8765`
- Signal: `120 Hz` tone from the phone
- Phone amplitude: `0.2`
- Placement: phone about `15 cm` right of the Mac, but not behind it
- Run mode: `--listen`
- Cancellation pattern: anti-tone off for the first `2 s`, then on/off/on in `2 s` blocks for the rest of the `8 s` tone

## Procedure
1. Run a longer phone-only baseline at the current placement.
2. Run the same longer setup with Mac cancellation active.
3. Listen to the tone window long enough to hear the on/off anti-tone blocks clearly.
4. Compare the reported tone metrics and the human impression.

## Success Criteria
- The tone window is long enough to hear the difference without replaying the run.
- The cancellation run still completes cleanly.
- The mic tone level is lower than the phone-only baseline.
- The audible result and the metrics point in the same direction.

## Artifacts
- `runs/phone_noise_lab_listenable_cancellation_phone/`
- `runs/phone_noise_lab_listenable_cancellation_mac/20260524-000356/`

## Results
- The first attempt was stale because the phone app was still holding the previous completed state; the aligned rerun after tapping `Connect` is the result that counts.
- Final aligned run:
  - `runs/phone_noise_lab_listenable_cancellation_mac/20260524-000356`
- Per-window tone magnitude at 120 Hz:
  - `off-1`: `20.87 dB`
  - `on-1`: `41.44 dB`
  - `off-2`: `20.49 dB`
  - `on-2`: `42.14 dB`
- The on blocks were clearly audible, but they were louder than the off blocks rather than quieter.
- The single before/after score in `report.json` is not a good summary for this gated A/B/A run.

## Conclusion
- The listenable A/B/A control pattern works.
- The current anti-phase / anti-amplitude setting is not yet a cancellation win for this run shape.

## Next Step
Tune phase and/or amplitude on the same 8-second gated pattern, or re-probe the secondary path for the live placement if we want the next run to target cancellation rather than just audibility.

## Notes
This was mainly an ear-check version of the existing cancellation test. It was useful for hearing the on/off pattern, but it also showed that the current anti-tone sign/level is wrong for actual reduction at this placement.
