# Experiment: how much of the recorded hums' airy noise can be cancelled, and with what (simulated)

## Status
- `done`. Cloud container; nothing was played or recorded. 2026-12-27, about 09:35 to 10:05 UTC. Written after
  the runs.

## Purpose
[The common score](2026-12-27_09-30_what_holds_the_recorded_hums_back.md) finds 10 of 48 recordings held back by
airy noise (under 1 dB even with every tone-like thing gone), and about half under 3 dB. How much of that can be
cancelled with the Mac, or with a microphone nearer the noise?

## Hypothesis
Airy noise cannot be foretold at the Mac's delay. With a microphone by the noise and a few ms of delay it can.

## Control and variable
The same recording without cancelling. Varied: the delay (1 s to 1 ms), with or without a microphone 10 cm from
the noise, the speakers (the Mac's measured response, or a pair 30 cm beside the head).

## Primary Metric
dB(A) off the whole sound, the common rule: 3 "clearly", 1 "partly".

## Run Command
    python -m noise_cancelling.simulate_airy recordings        # 9 min on 4 cores
    python -m noise_cancelling.simulate_airy recordings --learned   # 6 min

## Results
The 10 airy recordings. "Predicted" takes the microphone for the ear and has no speaker or room (a ceiling).
"Learned" has both: a made-up room, the noise 2 m away, a filter fitted to 20 s of sound with speaker paths 10%
off, then judged on the next 20 s with the head 2 cm moved; speakers beside the head.

| Recording | Predicted 42 ms | Predicted 1 ms | Learned 10 ms | Learned 3 ms | Learned 3 ms, Mac speakers |
| --- | --- | --- | --- | --- | --- |
| 124284 bathroom fan | 0.3 | 1.5 | 3.7 | 6.6 | 4.2 |
| 124285 bathroom fan | 0.8 | 2.7 | 3.7 | 6.5 | 3.7 |
| 339980 fridge | 0.0 | 0.1 | 2.2 | 3.6 | 2.7 |
| 344713 fan | 0.0 | 0.1 | 1.5 | 2.4 | 1.3 |
| 432712 computer fan | 0.4 | 0.7 | 2.5 | 4.0 | 2.4 |
| 515859 air conditioner | 0.1 | 0.6 | 3.1 | 5.2 | 2.9 |
| 524286 ventilation | 0.5 | 2.2 | 2.7 | 3.7 | 2.8 |
| 540305 electrometer | 0.3 | 1.1 | 0.8 | 0.9 | 0.7 |
| 754556 ventilation unit | 0.2 | 2.1 | 3.4 | 6.4 | 3.5 |
| 870769 aquarium pump | 0.0 | 4.7 | 4.4 | 8.6 | 4.0 |

All 48, "clearly" / "partly" / "no":

| Setup | clearly | partly | no | median dB(A) |
| --- | --- | --- | --- | --- |
| Predicted, 1 s ahead | 6 | 9 | 33 | 0.1 |
| Predicted, 200 ms | 13 | 11 | 24 | 1.1 |
| Predicted, 42 ms | 16 | 14 | 18 | 1.7 |
| Predicted, 1 ms | 25 | 14 | 9 | 3.2 |
| Learned, mic by noise, 10 ms, Mac speakers | 25 | 17 | 6 | 3.1 |
| Learned, mic by noise, 3 ms, Mac speakers | 31 | 12 | 5 | 4.0 |
| Learned, mic by noise, 10 ms, near speakers | 33 | 10 | 5 | 4.2 |
| Learned, mic by noise, 3 ms, near speakers | 38 | 5 | 5 | 5.7 |

The filter with room and noise known exactly (the first command) gives nearly the same counts (near speakers,
3 ms: 39 clearly), so learning it from 20 s of sound costs little. Noise 3.5 m away instead of 2 m: 38 clearly at
10 ms too.

A-weighted share of the airy ten above 1200 Hz: 7% to 78%. The simulation leaves it in, which caps each at 1 to
11 dB however good the rest is.

## Conclusion
- On the Mac alone the airy ten stay under 1 dB at 42 ms and mostly under 3 dB at any delay: the sound is not
  predictable from itself. More software does not change that.
- A microphone by the noise and about 3 ms from it to the speakers makes 8 of the 10 clearly quieter and 1 partly
  (speakers beside the head), 4 and 5 with the Mac's speakers. At 10 ms: 5 and 4.
- The Mac itself is too slow for that: a lead of 2 m of air is 5.5 ms. The only built-in round trip figure found
  is 42 ms on an M1 ([JUCE forum](https://forum.juce.com/t/macos-round-trip-latency/45278?page=2), someone
  else's, not checked on axel's Mac); [earlier](2026-12-25_00-20_noise_bands_and_delay.md) 30 to 50 ms was the
  guess. So the microphone needs its own electronics
  ([parts and prices](2026-12-25_04-25_reference_microphone_fan_rush.md), about €185, read on 2026-12-25).
- Corrects the earlier 22 dB for a fan's rush: that noise was made up and all under 1 kHz. The airy recordings
  give 1 to 9 dB.

## Limits
One small noise source (a wide vent does worse), a room that stays the same, microphones at the ears while
learning, speakers without a loudness limit. Each recording's spectrum is taken as the noise at the source. The
"predicted" columns assume a microphone at the ear.

## Decision
`discard` cancelling airy noise on the Mac alone. The microphone-by-the-noise box is the person's call.

## Next Step
If wanted: buy the parts and measure microphone-to-speaker delay first (stop if over 3 ms).
