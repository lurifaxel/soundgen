# Experiment: can a Mac on a bedside table cancel hums at a head on a pillow? (simulated)

## Status
- `done`. Simulation only, nothing was played. 2026-12-26, about 22:45 to 23:10 UTC.

## Purpose
Hums are most annoying at night, and a sleeper moves little. What would the ears gain, what does one more speaker
add, how long does it last when the sleeper shifts, and what must the app do differently?

## Method
`python -m noise_cancelling.simulate_bed` (480 rooms per pitch, about 3 minutes on 4 cores). Made-up bedrooms with
echo times 0.25 to 0.5 s, a ball for a head, the Mac 40 to 80 cm to one side, a steady noise at least 1 m away.
One phone reading per ear, 3 cm off it and 4% off, aimed by the app's `solve/ear_aim.aim` with `LIVE_CAUTION`.
Speakers: the measured speaker map (at 100 and 150 Hz about 7 dB weaker than at 300 Hz and up), and at their
best 15 dB louder than the noise from 55 cm (**assumed, not measured for a bedroom**). On the back both ears
count and the worse one is given; on the side only the upper ear counts. The extra speaker is like the Mac's,
40 to 80 cm to the other side. All figures use the volume limit below.

## Results, simulated

### Lying still: median dB quieter (three rooms in four do at least)
| Hz | back, Mac | back, Mac + 1 | side, Mac | side, Mac + 1 |
| --- | --- | --- | --- | --- |
| 100 | 5 (3) | 17 (10) | 21 (14) | 23 (18) |
| 150 | 7 (4) | 14 (9) | 17 (8) | 22 (15) |
| 300 | 6 (3) | 18 (15) | 21 (16) | 22 (19) |
| 450 | 6 (3) | 13 (9) | 17 (12) | 19 (15) |

On the back the Mac's two speakers stand together on one side and act almost as one, which cannot quiet two ears.

### After a shift: median dB (share of rooms where the ear gets louder than without)
| Hz | side, Mac: 5 cm | 10 cm | 20 cm | back, Mac + 1: 10 cm | 20 cm |
| --- | --- | --- | --- | --- | --- |
| 100 | 15 (1%) | 11 (3%) | 6 (11%) | 11 (4%) | 7 (12%) |
| 150 | 12 (1%) | 9 (5%) | 5 (13%) | 8 (5%) | 4 (17%) |
| 300 | 13 (3%) | 8 (8%) | 2 (33%) | 7 (15%) | 1 (41%) |
| 450 | 10 (6%) | 4 (21%) | 0 (51%) | 1 (42%) | -3 (75%) |

### Rolling over, on the old aim
- Measured on the back, then on the side (upper ear, Mac): 11, 7, 7 and 2 dB at 100, 150, 300 and 450 Hz.
- Measured on the side, then on the back (worse ear, Mac): 5, 3, 1 and -4 dB; louder in 12 to 83% of rooms.
- A real roll also moves the head, which was not simulated, so real figures will be worse.

### Noticing a shift in the dark
What the Mac's microphone hears changes by a median 0.04 to 0.4% of the noise at 100 to 150 Hz, and 0.4 to 5% at
300 to 450 Hz, for shifts of 5 to 20 cm. A reading is about 4% off and the noise's own level wanders more, so
**the Mac cannot tell from the hum or the anti-tones that the head moved.**

### Sensitivity
- **Speakers only 3 dB louder than the noise** (`--headroom-db 3`): back 2 dB at 100 to 150 Hz (3 with the extra
  speaker), side 3 dB (4 to 5). This matters more than anything else here.
- Readings 10% off instead of 4%: 1 to 5 dB less where the gain was large, otherwise about the same.

## Volume limit
Both from the noise measured at each ear:
1. each speaker alone plays at most 2 times it (+6 dB), so one speaker dropping out stays within +9.5 dB of the hum;
2. all speakers together, as they arrive, at most 1.2 times it (+1.6 dB), so when the hum stops the anti-tones
   left over are about as loud as the hum was, until the app notices (two readings).

It costs at most 0.3 dB. A first version, which added the speakers up without regard to phase and held the sum to
the noise, cost up to 10 dB with the extra speaker. After a shift, the loudest an ear gets in 99 rooms of 100 is
within 2.5 dB of what the hum alone reaches over the same places. The single
worst room reached 28 dB over the measured level, most likely because the hum nearly vanished at the measured
spot (not checked). This limit is in the
simulation only, not in the app.

## Limits
A ball for a head; no pillow, mattress or blanket; walls that reflect alike at all pitches. The pillow ear is not
scored. One steady tone at a time and no drift. The other speaker's own clock and delay are not modelled. A
partner's ears are not scored: anti-tones are aimed at one head and may make the hum louder beside it.

## Decision
`promote` to one short real test.

## Conclusion
Worth it for a low hum, lying on the side, with the Mac alone: about 17 to 21 dB at 100 to 300 Hz if still, about
9 to 11 dB after a 10 cm shift. On the back one speaker on the other side is needed (5 to 7 dB without it, 14 to
18 with). 450 Hz does not survive a night's movement. All of this needs speakers well louder than the hum.

## Next Step
About 5 minutes, lying on a bed with the Mac on the bedside table and the noise speaker across the room:

    python scripts/live_cancel.py --ears --positions 1 --source-wav sounds/buzz-150Hz.wav

Lie on the side, press `l` or `r` for the upper ear, then `c` with the phone there. Shift 10 cm and press `c`
again. It passes at 10 dB still and 5 dB shifted at 150 Hz.

## What the app would need at night
- A one-ear aim chosen by pose (it has `l` and `r`), measured per pose; a measurement on the back covers a roll
  onto the side better than the other way round.
- The volume limit above, on top of the existing cap on the command.
- Fade in over about 30 s; fade out over 1 to 2 s on any doubt, and never switch in one step.
- Fade down on a rustle heard by the Mac's microphone, and come back slowly. Not simulated.
- To notice a silent shift: try inaudible 18 to 20 kHz sonar from the Mac's own speakers, as
  [ApneaApp](https://homes.cs.washington.edu/~gshyam/Papers/apneaapp.pdf) does with a phone for breathing.
  Not tried here.
- Screen dark, Mac kept awake, notification sounds off.
