# Experiment: first listening to the masking sounds

## Status
- `done`. Run by the person on their Mac, about 21:52 UTC on 2026-12-26.
- Written afterwards, from the two saved logs in `runs/masking/` and what the person said.

## Purpose
Whether the [first masking version](2026-12-26_21-45_masking_a_fan_rush_simulated.md) is pleasant and usable.

## Setup
`Mask.command`, MacBook speakers and microphone, Mac volume 60, start level -32 dBFS (A-weighted).

## Results
- Too loud. In the first run the person pressed `-` six times within 3 s, to the lowest step (-50 dBFS).
- The person did not think the sounds could be turned off. The log shows space did switch off and on, so the
  keys and the screen did not make it clear. They expected a sound's own digit to turn it off.
- The microphone heard very little: below -110 dB per Hz in every band, falling steadily with pitch. Either
  no fan was running or the microphone's input level is low. So nothing was learned about masking a fan.

## Decision
- `tune`

## Conclusion
Start far quieter, make digits toggle, show what is on.

## Changes made
Volume 40 and start -46 dBFS (the top step, -22, is about the old start). `1` to `3` turn their sound on and off.
The screen lists each sound as ON or off. Checked in `tests/test_masking.py` only, not yet heard.

## Next Step
The person tries again with a fan recording (`sounds/bathroom-fan.wav`) playing on the other Mac.
