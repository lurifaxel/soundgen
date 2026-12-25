# Experiment: how much of a band of noise can be cancelled, by delay

## Status
- `done`
- Run time: 2026-12-25 about 00:20 to 00:30 UTC. Simulation and reading only; nothing ran on the Mac.

## Purpose
Can the app ever cancel more than steady tones, such as a fan's rush, and is a native low-latency audio
path worth a milestone?

## Hypothesis
A band of noise stays predictable for about the inverse of its width, so at 192 ms only tones gain 6 dB,
and even at 10 ms only bands a few hertz wide do.

## Control
12 rooms of `simulate_ears`, two speakers, the room known exactly, head still, the Mac microphone's noise
floor 30 dB under the band.

## Variable
The band's width, centre (100 to 500 Hz), shape, and the delay (192, 50, 20, 10 ms).

## Primary Metric
The widest band that still gives 6 dB at both ears together, median room.

## Run Command
`python -m noise_cancelling.simulate_bands --rooms 12` (6 minutes on 4 cores).

## How short the delay can get
- On this Mac, through Python and PortAudio: 192 ms in the quiet test, 171 ms on the same default setting
  later, 114 ms with `latency="low"`, which then stalled and gained 41 ms
  ([delay and stalls](2026-12-24_19-10_delay_and_stalls.md)).
- Apple's documentation says a stream's and its device's latency add up
  ([AudioHardwareStream.latency](https://developer.apple.com/documentation/coreaudio/audiohardwarestream/latency));
  it gives no figure for any MacBook.
- Users' measurements with built-in microphone and speakers, not checked by us: about 33 ms at a 32-sample
  buffer and 76 ms at 1024 on an older Mac
  ([Max forum](https://cycling74.com/forums/max-coreaudio-round-trip-latency)); an M1 minimum of about
  40 ms as an anecdote ([JUCE forum](https://forum.juce.com/t/m1-internal-audio-round-trip-latency-is-off/45357)).
  Two GitHub reports with newer measurements could not be fetched.
- So a native path might reach 30 to 50 ms on the built-in speakers and microphone. 20 ms is doubtful and
  10 ms is not to be counted on.

## Results
```
resonance: median dB over 12 rooms, by the band's width in Hz
   Hz   ms   0.25    0.5      1      2      5     10     20     50    100   widest at 6 dB
  100  192    5.6    3.3    1.5    0.4    0.0    0.0    0.0    0.0    0.0   none
  100   50    9.9    7.4    5.2    3.3    1.9    1.4    0.9    0.7    0.6   0.5
  100   20   12.7   10.1    7.9    5.9    4.0    3.4    2.3    2.0    1.8   1
  100   10   14.4   12.2   10.0    7.9    6.3    5.1    3.7    2.7    2.4   5
  200  192    5.8    3.5    1.6    0.5    0.0    0.0    0.0    0.0    0.0   none
  200   50   10.8    8.0    5.4    3.1    1.1    0.6    0.4    0.3    0.4   0.5
  200   20   14.2   11.4    8.8    6.3    3.5    2.2    1.8    1.4    1.5   2
  200   10   17.2   14.4   11.7    9.1    6.0    4.2    2.9    2.3    2.2   5
  300  192    5.4    3.1    1.4    0.4    0.0    0.0    0.0    0.0    0.0   none
  300   50    9.9    7.3    5.0    3.1    1.5    0.7    0.4    0.4    0.4   0.5
  300   20   12.2    9.6    7.3    5.4    3.3    2.3    1.7    1.4    1.4   1
  300   10   13.6   11.1    8.8    6.9    4.4    3.1    2.3    2.1    2.0   2
  500  192    5.3    3.0    1.3    0.3    0.0    0.0    0.0    0.0    0.0   none
  500   50    9.5    6.8    4.5    2.7    1.0    0.4    0.2    0.3    0.3   0.5
  500   20   12.1    9.3    6.7    4.7    3.0    1.7    1.4    1.1    1.2   1
  500   10   13.2   10.4    7.8    5.7    4.1    2.7    1.9    1.6    1.5   1

steep: median dB over 12 rooms, by the band's width in Hz
   Hz   ms   0.25    0.5      1      2      5     10     20     50    100   widest at 6 dB
  100  192   34.7   28.1   21.3   11.8    1.8    0.3    0.0    0.0    0.0   2
  100   50   42.1   38.0   33.7   27.0   14.6    7.0    2.5    1.1    0.8   10
  100   20   44.0   40.9   37.0   30.6   19.4   14.7    9.3    2.7    2.1   20
  100   10   44.6   41.9   38.0   32.0   19.6   16.5   13.6    6.0    2.6   20
  200  192   34.1   27.5   20.7   11.3    1.3    0.1    0.0    0.0    0.0   2
  200   50   41.2   38.0   33.6   27.3   15.6    6.4    1.6    0.5    0.4   10
  200   20   43.2   41.1   37.7   33.5   23.9   15.2    8.7    2.8    1.7   20
  200   10   44.1   42.2   39.3   35.2   27.4   20.0   13.4    5.0    2.8   20
  300  192   34.3   26.6   20.5   11.1    1.3    0.1    0.0    0.0    0.0   2
  300   50   41.2   36.0   31.9   23.0   12.3    4.8    1.4    0.5    0.4   5
  300   20   42.9   38.5   32.5   22.8   14.3    9.5    3.8    2.5    1.9   10
  300   10   43.5   38.9   32.6   22.9   14.2   11.2    4.9    3.3    2.6   10
  500  192   33.5   26.0   19.5    9.9    1.2    0.1    0.0    0.0    0.0   2
  500   50   40.3   35.6   30.8   23.8   11.4    5.1    1.3    0.4    0.3   5
  500   20   41.9   38.1   34.0   28.3   15.4    8.6    3.6    1.9    1.2   10
  500   10   42.4   39.0   35.0   29.4   16.3    9.3    4.7    3.1    2.0   10
```

As a check on the code: a single resonance in free space is predictable to 6 dB up to a width of
`-ln(0.75) / (2 pi delay)`, which is 0.24, 0.9, 2.3 and 4.6 Hz at the four delays. The rooms give the
same order of size.

## Conclusion
Widest band with 6 dB, resonance-shaped (like most real humps in noise), 100 to 500 Hz:

| Delay | Resonance | Steep-sided |
| --- | --- | --- |
| 192 ms | none, not even 0.25 Hz | 2 Hz |
| 50 ms | 0.5 Hz | 5 to 10 Hz |
| 20 ms | 1 to 2 Hz | 10 to 20 Hz |
| 10 ms | 1 to 5 Hz | 10 to 20 Hz |

- Covered: steady tones, at today's delay. A fan's blade tones, a fridge or other motor hum, a transformer,
  while their pitch holds still.
- Not covered at any of these delays: a fan's rush, traffic rumble, speech, music. These are tens to hundreds
  of hertz wide.
- A native path is not worth a milestone for this goal. Going to 50 ms or even 10 ms turns "tones only" into
  "tones that wander a little", not into broadband cancelling.

## Decision
- `discard` the native low-latency path as a way to cancel broadband noise.

## Next Step
None for this question. Look at it again if real hums on the Mac drift too fast for the follower, which is
a different matter from the bound measured here.

## Notes
- These are upper limits for any method that predicts from the Mac's own microphone. A reference microphone
  near the noise source, hearing it earlier than the ears do, would change the answer: each metre of lead
  is about 3 ms.
