# Experiment: a soft sound against a fan's rush (simulated)

## Status
- `done` (simulated). Nobody has listened to it yet.
- Start and end: 2026-12-26, about 21:45 UTC

## Purpose
A first version of masking for the person to hear. A rush cannot be cancelled with the Mac alone
([bands and delay](2026-12-25_00-20_noise_bands_and_delay.md)); covering it up needs no calibration.

## Hypothesis
Noise shaped to the heard rush follows its spectrum within 4 dB from 150 to 2000 Hz, and the program's
loudness changes only on a key press.

## Primary Metric
The largest band difference between the soft noise and the made-up rush, 150 to 2000 Hz.

## Setup
No sound played. A made-up rush, strongest at 400 Hz, in place of the microphone; the sounds read back
from the samples that would be played. `python -m pytest tests/test_masking.py`, and `python -m
noise_cancelling.masking.run` with a stand-in sound system and keys `2`, `+`, `q`.

## Results
- Under 4 dB in every band from 150 to 2000 Hz.
- It fades in over 5 s, holds the same level for a minute, and `q` fades it to silence. The microphone is
  closed before anything plays.
- At the loudest step, under 0.1% of samples clip, also for a rumbling room.

## Decision
- `promote`: let the person hear it.

## Conclusion
The program does what was meant. Whether it makes a real fan less noticeable, and whether any of the three
sounds is pleasant, only listening can say. The start loudness at volume 60 is a guess.

## Next Step
The person runs `Mask.command` beside the fan and says which sound works, and at what loudness. Each run
saves the room's band levels and the keys pressed in `runs/masking/`.
