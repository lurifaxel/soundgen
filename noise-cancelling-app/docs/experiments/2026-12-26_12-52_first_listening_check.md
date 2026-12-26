# Experiment: first listening check by ear, cancelling switched on and off

## Status
- `done` for the 150 Hz tone; axel asked to stop before the transformer hum.
- 2026-12-26, about 12:52 UTC.

## Purpose
Whether a person with an ear by the phone hears live cancelling.

## Setup
This Mac at volume 55 cancelling one tone, the other Mac playing 150 Hz at player volume 60, the phone left
propped with axel's ear next to it. After 20 s of settling, off and on three times, 8 s each, every switch
said aloud (axel found the voice loud; since then it is off and the switches show on screen). Not blind.

## Run Command
```bash
python scripts/listening_test.py --player http://axels-MacBook-Pro-for-Steep.local:8766
```

## Results
- axel: "Cool! Very noticeable".
- The controller reported up to about 30 dB at the phone at times.
- The run ended in an error: the player on the other Mac had stopped answering, so no report was saved.

## Decision
`promote`

## Conclusion
The first time a person has said the cancelling is heard. One tone, announced, one listener; where the ear was
was not measured.

## Next Step
When axel wants to: the transformer hum, then blind rounds.
