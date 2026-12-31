# Does the Mac app's measurement beside the head make that spot quieter?

Simulated, no hardware. Written afterwards, from the run of `quiet-replay --beside`.

## Setup

A made-up Mac with hums at 110 and 140 Hz, and a made-up phone with its own ways from the two speakers, its own hum
level and phase, sound at 8 kHz and a clock 40 parts in a million fast (`mac/Sources/QuietCore/MadeUp.swift`).
Always-on listens for 30 s, `measureBeside` measures and keeps (`Beside.swift`), then always-on goes on for 40 s
from the kept setting. Level at the phone is read against the same hum with nothing played.

## Result

| Hum | At the measurement's own check | With always-on playing what was kept |
| --- | --- | --- |
| 110 Hz | 10.4 dB quieter, kept | 10.4 dB quieter |
| 140 Hz | 10.4 dB quieter, kept | 8.6 dB quieter |

## What it means

The method and the hand-over to always-on work: 70 % of the exact anti-tone gives 10 dB at best, which is what was
read. The made-up room is exact and quiet, so this says nothing about how much a real head hears, nor about a
phone's lost sound, a moving phone or hums above 160 Hz (always-on takes none there yet).
