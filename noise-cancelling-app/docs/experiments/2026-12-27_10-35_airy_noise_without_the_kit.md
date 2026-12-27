# Experiment: a microphone by the noise on the Mac itself, without the kit (simulated)

## Status
- `done`. Cloud container; nothing was played or recorded. 2026-12-27, about 09:51 to 10:35 UTC. Written after
  the runs.

## Purpose
[With its own electronics](2026-12-27_09-35_airy_noise_on_recorded_hums.md) a microphone by the noise helps most
recordings. How much is left if a cheap wired microphone goes into the Mac, which also does the filtering?

## Hypothesis
It depends on the Mac's delay: a few metres of head start do not cover 40 ms or more.

## Control, variable, metric
The same recording without cancelling. Varied: total delay (microphone to speaker) and noise-to-head distance.
Count of 48 recordings with 3 dB(A) or more off the whole sound (in brackets 1 dB or more).

## Method
`python -m noise_cancelling.simulate_airy_reach recordings --rooms 3` (and `--delays 114 192`): the learned
filter of `simulate_airy`, the Mac's own speakers with their measured response, microphones at the ears while
learning, head then moved 2 cm.

## Results
| Noise | 1 ms | 3 ms | 5 ms | 10 ms | 20 ms | 42 ms | 114 ms | 192 ms |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 1 m | 27 (43) | 24 (42) | 23 (42) | 18 (41) | 17 (35) | 12 (29) | 6 (24) | 6 (22) |
| 2 m | 30 (43) | 30 (43) | 29 (42) | 25 (41) | 19 (41) | 11 (29) | 7 (23) | 6 (20) |
| 3.5 m | 36 (43) | 36 (43) | 36 (43) | 34 (43) | 28 (42) | 18 (40) | 13 (27) | 8 (25) |
| 5 m | 35 (43) | 35 (43) | 34 (43) | 34 (43) | 28 (43) | 20 (38) | 11 (28) | 10 (23) |

Delays: 114 and 192 ms were [measured on this Mac](2026-12-24_19-10_delay_and_stalls.md) through Python at its
"low" and default settings. 42 ms is someone else's M1
([JUCE forum](https://forum.juce.com/t/macos-round-trip-latency/45278?page=2)). 1 to 20 ms are assumed: nothing
here has measured a Mac that fast, and small block sizes were never tried.

The 10 airy recordings are the hard ones: with the Mac's speakers none reaches 3 dB at 10 ms (9 reach 1 dB; 2 m,
`simulate_airy --learned`), 4 do at 3 ms. Most of the gain in the table is on humming and ringing sounds.

## Conclusion
- At the delays measured so far the microphone adds little: 6 to 13 recordings.
- At 10 ms it would be 25 at 2 m and 34 at 3.5 m, with a microphone and software only.
- The airy noise itself still needs about 3 ms, which means the separate electronics.

## The cheapest useful setup
1. Free: run `python scripts/delay_probe.py` on the Mac (30 s, quiet sweeps). It tries block sizes 32 to 512.
2. If it shows about 20 ms or less: a wired microphone on a long cable by the noise (for example the 6 m
   [Saramonic SR-ULM10](https://long-mcquade.com/234761/Pro-Audio-Recording/Cables/Saramonic/SR-ULM10-USB-Lavalier-Microphone-6m.htm);
   price not confirmed). The real-time filter for it is not built.
3. If not: nothing on the Mac gets there, and the [kit](2026-12-25_04-25_reference_microphone_fan_rush.md) is
   the way.

Of what axel is known to own, the Pixel and the second MacBook only reach the Mac over a network, and the JBL
speakers over Bluetooth: both slower. Whether axel has wired earbuds with a microphone is not known.

## Limits
As for the earlier note. A USB microphone has its own clock, which needs drift correction that may add delay;
not measured. Whether macOS keeps its speakers selected with a microphone in the headphone jack was not checked.

## Decision
`keep`: measure the delay before buying anything.

## Next Step
axel runs the probe when real tests resume.
