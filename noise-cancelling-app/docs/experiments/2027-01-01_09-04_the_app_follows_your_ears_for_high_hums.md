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
| 0, 0 cm | 10.7 and 9.9 dB | 8.0 and 7.6 dB |
| +5, 0 cm | 10.8 and 11.1 dB | 7.7 and 5.3 dB |
| -8, +2 cm | 9.4 and 7.5 dB | 4.6 and 6.7 dB |
| +4, -5 cm | 8.4 and 6.4 dB | 6.8 and 2.8 dB |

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
