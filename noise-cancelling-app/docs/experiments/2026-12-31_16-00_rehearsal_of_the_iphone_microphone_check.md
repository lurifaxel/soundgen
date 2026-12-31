# Experiment: rehearsal of the iPhone-as-microphone check

## Status
- `done` (simulated, no hardware and no sound)
- Start time: 2026-12-31:16-00 UTC
- End time:   2026-12-31:16-15 UTC

## Purpose
Whether `scripts/iphone_mic_check.py` tells a good microphone from a bad one, before it meets the real iPhone.

## Hypothesis
A made-up iPhone with a 40 ppm clock and 0.1 s late sound passes every question, and each fault fails its own.

## Setup
Made-up Mac, iPhone and room in made-up time (`phone/mic_check_made_up.py`): no echoes, a flat iPhone, a quiet
floor. Run command: `python scripts/iphone_mic_check.py --rehearse [--fault fade|drop|slow]`, about 5 s each.

## Results

| Run | Failed | Numbers |
| --- | --- | --- |
| no fault | nothing | drift -40 ppm, jitter 0.0 degrees, sound in the program after 0.17 s, 120 Hz 24.7 dB quieter |
| `fade` (hum turned down over 40 s) | level | wander 4.8 dB; cancelling still gave 24.6 dB |
| `drop` (silent once held) | at_ear | 29 s of silence |
| `slow` (0.6 s late) | delay | 0.65 s; cancelling still gave 22.5 dB |

## Decision
- `promote`

## Conclusion
The script and the app's reading path work on made-up input. **Nothing is known yet about a real iPhone**: the
made-up one does no filtering, so whether 90 to 160 Hz survive, and the pass limits, are untested.

## Next Step
When axel says the hardware is back: the runbook's "The iPhone as the Mac's microphone", one run.
