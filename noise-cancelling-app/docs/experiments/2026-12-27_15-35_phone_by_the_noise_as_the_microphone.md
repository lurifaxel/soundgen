# Experiment: following the noise from a phone lying by it (simulated, and today's runs)

## Status
- `keep`, behind `--phone-by-noise`; not tried on real hardware. Cloud container, nothing played. 2026-12-27, about
  15:35 to 15:50 UTC.

## Purpose
axel: could the phone be the microphone by the noise, where it hears the anti-tones less? The Mac cannot follow
weak tones it drowns ([2026-12-27_15-45](2026-12-27_15-45_why_the_first_real_comparison_got_so_little.md)). The
earlier phone note ([2026-12-26_22-00](2026-12-26_22-00_phone_by_the_fridge_as_a_head_start.md)) assumed perfect
speakers and compared only delay and room noise, so it did not test this.

## Method
Throwaway scripts on the desk of `simulate_live_ears` (speaker paths off by level, 10% wobble in what the Mac
hears), with the Mac hearing each tone's anti-tone 0.4 to 6 times louder than that desk gives, so that it hears
them 1 to about 15 times the noise, as on axel's Mac. Phone: the noise, plus a share of the anti-tones at the
Mac (1/30, assumed), 0.3 or 1 s late, its clock 30 ppm off. 90 s, dB(A) quieter at the ears after 20 s.

## Results
Test hum (`sounds/machine-hum-120Hz.wav`): today 0.6, continuous 0.6, phone 2.9 (0.3 s) and 2.6 (1 s).

30 fridges and freezers:

| | mean | at least 1 dB | 1 dB better than today | 1 dB worse |
| --- | --- | --- | --- | --- |
| today | 0.32 | 3 | | |
| continuous | 0.40 | 5 | 2 | 0 |
| phone, 0.3 s | 1.33 | 12 | 10 | 0 |
| phone, 1 s | 1.19 | 13 | 11 | 0 |

- Clocks: without tracking them the hum got 2 dB **louder**. Read on both microphones, the loudest tone at the Mac
  gives the turn for all; that did as well as knowing it.
- The committed follower on the hum: 2.8 (0.3 s), 2.0 (1 s), 2.5 and 2.2 with the clock 200 ppm off.
- Phone hearing more of the anti-tones, leak measured at the start: a tenth of the Mac's, 1.3 dB; a third, 0 (the
  runaway guard stops it).
- The other Mac by the noise (0.1 s late): 3.0 on the hum. Not built: it would need its own network audio.
- Today's four runs: the phone's readings arrive steadily (20 to 25 ms scatter in the logs), but its stretches of
  silence are about 2.5 s, too short to measure the clocks' drift (-100 to +400 ppm, noise included).
- `tests/rehearsal.py` with the real phone server and a fake phone: more than 6 dB at the ear's place.

## Limits
How much of the anti-tones a phone by the noise hears is assumed, and so is that the tones are as strong there as
at the Mac. A room can have a weak spot for one tone where the phone lies. Nobody can measure the ears while the
phone is away, so the real test is by ear.

## Decision
`keep` as a switch; today's way stays the default.

## Next Step
axel: `python scripts/phone_by_noise.py`, the phone within a hand's width or two of the noise, space for off and
on. Its log has every phone reading, which gives the real clock drift and leak.
