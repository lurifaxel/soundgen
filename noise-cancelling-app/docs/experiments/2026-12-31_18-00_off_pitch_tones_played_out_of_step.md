# Experiment: are tones off their calibrated pitch played in step? (simulated)

## Status
- `done`. Cloud container, 2026-12-31, about 17:30 to 18:00 UTC. Nothing was played or recorded.

## Purpose
After [the delay note](2026-12-31_17-00_follower_delay_and_settings.md): does the loop delay also matter for how a
drifted tone is played?

## Method
`tests/test_ear_rig_delay.py`: the app's own `ear_rig.Rig` and `MacAudio`, the microphone hearing the left speaker
0.19 s late, a 120 Hz command played with a drift of 0, +1 and -2 rad/s. Then the rehearsal of `live_cancel.py --ears`.

## Results
- Before: a tone off its pitch by d rad/s was heard d × 0.19 rad late (0.19 rad at 1 rad/s), exactly the delay.
  Cancelling then cannot get better than about 2·sin(d × 0.19 / 2): -14 dB at 1 rad/s, -8 dB at 2, nothing near 5.5.
- After playing it d × delay ahead: in step to within 0.05 rad.
- The rehearsal of an ear measured wrong, with continuous following: about 2 runs in 3 passed before; 4 of 4 once
  the app's recording wrapper also passed the delay on. It had not, so the first delay fix only ever gave the live
  app the 0.2 s fallback.

## Limits
The desk of the simulators (`simulate_live_ears`) does not model this: it plays every command in step. So earlier
simulated gains on drifting hums assumed it, and the real Mac could not reach them. Not tried on the real Mac: the
sign and size rest on the stream's clock, as the test above models it. `always_on` corrected for it already.

## Decision
`promote`, in `ear_rig.Rig.play`, so ear mode, continuous and phone following all get it.

## Conclusion
This may be why real runs stopped tones with "the speakers are not heard as at the speaker test".

## Next Step
`python scripts/compare_following.py` on hardware.
