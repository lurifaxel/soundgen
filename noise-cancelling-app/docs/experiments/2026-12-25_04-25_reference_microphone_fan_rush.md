# Experiment: a fan's rush, with a reference microphone next to the fan

## Status
- `done`
- Run time: 2026-12-25 about 04:20 to 05:00 UTC. Simulation and web reading only; nothing ran on the Mac and
  nothing was bought. The main run took about 30 minutes on 4 cores.

## Purpose
Would extra hardware let us cancel broadband fan noise, and what is the least hardware that would show it?
Follows [bands and delay](2026-12-25_00-20_noise_bands_and_delay.md), which found that predicting from the
Mac's own microphone cannot.

## Hypothesis
With a microphone beside the noise that hears it earlier than the ears do by more than the whole delay, a fan's
rush drops by 10 dB or more at both ears. With less lead than delay, it barely drops.

## Control
12 made-up rooms per noise distance (echo time 0.4 s). Noise falling 3 dB an octave, judged 50 to 1000 Hz.
Room, noise and head known exactly; the best past-only filter from one microphone to two speakers (0.2 s,
least squares), so these are upper limits. Hiss at the microphone 30 dB under the noise.

## Variable
- Noise 1, 2 or 3.5 m from the head, microphone 10 cm from it: a lead of 2.6, 5.5 or 9.9 ms.
- Electronic delay 50, 30, 10, 3, 1 ms.
- The Mac's speakers (55 cm away, rolled off below 150 Hz, a guess) or speakers 30 cm to each side of the head
  (rolled off below 60 Hz).
- The Mac's own microphone instead of the one by the noise.
- Head still, or moved 2 cm after the filter was made.

## Primary Metric
Median dB at both ears together, 50 to 1000 Hz.

## Run Command
`python -m noise_cancelling.simulate_reference --rooms 12`

## Results
Microphone by the noise, speakers near the head, 50 to 1000 Hz, head still / moved 2 cm:

| Delay | lead 2.6 ms | lead 5.5 ms | lead 9.9 ms |
| --- | --- | --- | --- |
| 50 ms | 0.8 / 0.7 | 0.9 / 0.9 | 1.6 / 1.6 |
| 30 ms | 1.4 / 1.3 | 2.2 / 2.2 | 3.5 / 3.3 |
| 10 ms | 2.8 / 2.7 | 6.4 / 6.0 | 12.8 / 11.0 |
| 3 ms | 4.4 / 4.1 | 22.0 / 15.4 | 19.9 / 14.9 |
| 1 ms | 22.7 / 13.9 | 22.0 / 15.5 | 19.7 / 14.9 |

The same with the Mac's speakers:

| Delay | lead 2.6 ms | lead 5.5 ms | lead 9.9 ms |
| --- | --- | --- | --- |
| 50 ms | 0.6 / 0.6 | 0.8 / 0.7 | 1.3 / 1.3 |
| 30 ms | 1.1 / 1.0 | 1.6 / 1.6 | 2.8 / 2.7 |
| 10 ms | 2.3 / 2.2 | 4.5 / 4.4 | 7.3 / 7.1 |
| 3 ms | 3.3 / 3.2 | 7.6 / 7.1 | 10.8 / 9.8 |
| 1 ms | 5.3 / 4.8 | 9.3 / 8.5 | 11.0 / 10.0 |

By band, lead 5.5 ms, delay 3 ms, head still / moved 2 cm:

| Speakers | 50-125 | 125-250 | 250-500 | 500-1000 Hz |
| --- | --- | --- | --- | --- |
| near | 19.1 / 18.6 | 25.7 / 22.1 | 25.9 / 18.6 | 24.8 / 12.0 |
| Mac | 9.4 / 9.4 | 11.3 / 11.4 | 8.2 / 7.9 | 5.0 / 4.5 |

With the Mac's own microphone no case passed 4.7 dB (the best: 3.5 m, near speakers, 1 ms).

The Mac speaker model's roll-off is a guess, so the 2 m, 3 ms case was repeated in the same rooms with other
roll-offs at the Mac's position (throwaway script): 150 Hz 4th order 7.6 dB, 100 Hz 2nd order 9.4 dB, none
9.5 dB. The roll-off costs about 10 dB below 250 Hz; above 250 Hz the speakers' position is the limit.

## Cheapest hardware that would show it
Prices are from the sellers' pages as read on 2026-12-25 (some are stored copies up to two months old),
before shipping and tax.

| Part | Price |
| --- | --- |
| [Teensy 4.1](https://www.sparkfun.com/teensy-4-1-without-ethernet.html) | $29.60 |
| [Teensy audio board](https://www.sparkfun.com/teensy-4-audio-shield-rev-d.html) | $9.80 |
| [Microphone with preamp](https://www.adafruit.com/product/1063) | $6.95 |
| [Small powered speakers](https://us.creative.com/p/speakers/creative-pebble) | $23.74 |

About $70 plus cables and pin headers. Its delay is not confirmed: the audio library's usual blocks of 128
samples are too slow for this, and shorter blocks plus the converter's own filters were not measured or found
documented. The alternative with a stated figure is
[Bela Gem Stereo](https://eu.shop.bela.io/products/bela-gem-stereo), €156 as a starter kit, whose maker gives
[under 1 ms round trip](https://bela.io/products/bela-gem-stereo-and-multi/): about €185 with microphone and
speakers. Either needs its own adaptive filter code (C++). Measuring can use the phone or the Mac's microphone.

## Decision
- `tune`: extra hardware can cancel a fan's rush in simulation. Buying it is the person's call.

## Conclusion
- Extra hardware is needed for a rush: a microphone by the noise, electronics of about 3 ms or less, and
  speakers near the head give 22 dB (15 dB after a 2 cm head move) with the fan 2 m away.
- The lead must exceed the electronic delay plus the speaker-to-ear time (about 1 ms near, 1.6 ms for the Mac).
  At 1 m and 3 ms it does not: 4 dB.
- A faster app on the Mac with a microphone by the fan is not enough: 3.5 dB at most at 30 ms.
- Earlier rough figures that this corrects: 1 m is not enough lead at 3 ms (2 m is), and cancelling does not
  stop at 500 Hz: 500 to 1000 Hz still gave 12 dB after a 2 cm move with near speakers.

## Next Step
If the person wants it: buy one set, measure the delay from microphone to speaker first (stop if over 3 ms),
then cancel a fan 2 m away at a microphone where the head would be.

## Notes
Optimistic in these ways: everything known exactly (a real adaptive filter must learn the paths and follow the
head), one compact noise source, the microphone's own pick-up of the speakers ignored, no loudness limit on
the speakers, and a filter designed at 0.4 ms steps.
