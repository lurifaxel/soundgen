# Experiment: Phone noise lab first cancellation try

## Status
- `done`

## Purpose
See whether the Mac can reduce the phone tone at the mic using the current placement, a measured secondary path, and a simple first-pass anti-tone.

## Hypothesis
If we measure the Mac speaker-to-mic path first, then run an anti-tone at 120 Hz, the tone at the mic will go down compared with the phone-only baseline.

## Setup
- Phone: Android dev build of `mobile/phone-noise-source`
- Mac: standalone phone control server + Mac ANC tone runner
- Control path: `adb reverse tcp:8765 tcp:8765`
- Default URL: `http://127.0.0.1:8765`
- Signal: `120 Hz` tone from the phone
- Mac output: anti-tone from Mac speakers
- Placement: phone about `15 cm` right of the Mac, but not behind it
- Tone amplitude on phone: `0.2`

## Procedure
1. Measure the Mac speaker-to-mic secondary path.
2. Start the phone tone from the standalone control server.
3. Run the Mac tone cancellation path against that live tone.
4. Stop the phone tone and compare the mic metrics to the earlier phone-only baseline.

## Success Criteria
- The phone tone stays playing while the Mac anti-tone run is active.
- The Mac cancellation run completes.
- The mic tone level is lower than the phone-only baseline, or at least we learn why it is not.

## Artifacts
- `runs/phone_noise_lab_cancellation/`
- `runs/phone_noise_lab_cancellation_probe/20260523-235329/`
- `runs/phone_noise_lab_cancellation_mac/20260523-235402/`

## Results
- Secondary-path probe:
  - `latency_samples`: `6932.0`
  - `latency_ms`: `144.41666666666666`
  - `confidence`: `36.91290971087717`
- Mac cancellation run:
  - `estimated_reduction_db`: `50.95091363293776`
  - `before tone_mag_db`: `41.47606400558053`
  - `after tone_mag_db`: `-9.47484962735723`
  - `before wideband_rms_db`: `-47.08184197095911`
  - `after wideband_rms_db`: `-63.63050160331574`

The first live cancellation attempt worked: the Mac anti-tone pulled the 120 Hz tone down a lot at the mic.

## Conclusion
We have a real cancellation path now, not just measurement. The anti-tone setup is strong enough to beat the phone-only baseline at this placement.

## Next Step
Repeat the same cancellation once more to check repeatability, then decide whether to tighten phase/amplitude tuning or move on to a slightly longer run.

## Notes
This is the first attempt at actual cancellation, not just measurement. A phone-only baseline already exists from the quick sweeps.
