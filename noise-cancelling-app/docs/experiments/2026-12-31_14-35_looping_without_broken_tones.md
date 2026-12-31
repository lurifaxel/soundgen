# Experiment: looping short recordings without breaking their tones (simulated)

## Status
- `done`. On the main Mac, 2026-12-31, about 14:23 to 14:40 UTC. Nothing was played or recorded.

## Purpose
[Looping hid what following does](2026-12-31_14-25_new_home_spots_and_loop_seams.md). Fix the desk, and see
whether the fading of the two home drones holds.

## Method
`noise_cancelling/loop_sound.py`: tones that hold through the whole recording (read in 2 s pieces, against the
noise 1.5 to 3.5 Hz aside) run on unbroken; everything else is repeated as before. Used by `simulate_live_ears`,
`simulate_continuous` and `score_hums`. Then `score_hums`, `simulate_live_ears` and `simulate_continuous` on the
home spots. Tests: `test_loop_sound`, `test_simulate_live_ears`, `test_score_hums`, `test_simulate_continuous`,
`test_predict_ears`, `test_phone_follow`.

## Results
Ear mode, simulated, left / right ear:

| Recording | Drone before | Drone now | Whole, unweighted | Whole, dB(A) | Best possible |
| --- | --- | --- | --- | --- | --- |
| bathroom pump, 100 Hz | about 0 | 14 / 14 dB | 4.9 dB | 0.3 | 29 dB; 5.2 / 0.3 |
| dehumidifier, 100 Hz | about 0 | 16 / 14 dB | 0.9 dB | 0.2 | 29 dB; 2.8 / 0.6 |

- The dehumidifier's second tone (87 Hz, level uneven by a sixth between pieces) is not judged steady, so it is
  still repeated with its seam. Run on unbroken too, the whole sound gets 2.0 dB quieter, unweighted.
- The earlier "20 to 30 dB" was from a looser hand-made version: it is 14 to 16 dB with this one.
- In dB(A) no home spot's score reaches 1 dB, as before. Continuous following: 0.3 on both.

## Limits
A tone steady over 10 s is assumed to stay so; drift or swell slower than that cannot be seen, so these are
optimistic for the real hum. Made-up desk. The 100 Hz level the speakers can give and what the Mac's microphone
hears of so faint a tone are not tested. Looped recordings of other studies were not scored again.

## Decision
`keep`.

## Conclusion
The drones can be faded in simulation; the rush stays.

## Next Step
Try ear mode on the pump or the dehumidifier when the hardware is back.
