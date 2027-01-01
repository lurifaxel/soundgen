# Experiment: can the Mac app follow the ears for a high hum? (made-up input)

## Status
- `done`. Cloud container; nothing was played. 2027-01-01. Written after the runs.

## Purpose
axel chose to add ear following for high hums to the Mac app as an option. Does the port keep both ears quieter
when the head moves?

## Method
- `quiet-replay --follow`: a made-up Mac and phone with a 700 Hz hum. The phone's way from each speaker and from
  the noise changes with where it is (straight-line delays; gains fixed, no echoes, no head shadow).
- `measureEars` asks for five places at each ear (as usual, 5 cm to each side, 5 cm forward and back). Then the
  head is moved and each ear is scored against no anti-tone, once following and once with the usual aim kept.

## Results

| Head moved (sideways, forward) | Following, left and right | Not following |
| --- | --- | --- |
| 0, 0 cm | 15.4 and 10.4 dB | 10.6 and 8.7 dB |
| +5, 0 cm | 15.9 and 13.3 dB | 10.1 and 3.0 dB |
| -8, +2 cm | 11.0 and 10.0 dB | 4.0 and 9.1 dB |
| +4, -5 cm | 11.0 and 5.0 dB | 7.5 and 1.2 dB |

**Corrected 2027-01-01, after an automated review of PR 504:** the first version gave the aim the speakers' paths and
the ears' noise in different terms. The check did not see it, because its made-up hum was as loud at the ear as at
the Mac (6 to 11 dB then). The made-up ear now hears it three times louder: with the old code the worst ear was at
3.3 dB, and the table is the mended code.

The made-up room is far kinder than a real one: with echoes a fixed aim at 700 Hz loses much faster
(`lessons.md`), so neither column says what a person hears.

## Differences from the scripts (`live_ears_spots.py`)
- A hum is followed only above 200 Hz.
- One round of the speakers a place, read over 0.6 s through the app's own sound path: about 7 s a place plus the
  move, estimated at two minutes for both ears (the scripts: about one).
- The speakers' limit is applied by cutting each one off, not solved for.
- Measurements are kept until the app quits.

## Decision
`keep`. A real test is listed in [real tests](../real-tests.md).
