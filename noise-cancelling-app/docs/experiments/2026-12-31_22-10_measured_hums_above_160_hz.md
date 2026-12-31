# Can always-on play hums above 160 Hz from a measurement beside the head?

Simulated, no hardware. Written afterwards, from the runs.

## Change

The start guess stops at 160 Hz, and always-on took on nothing above it, even where `phone_beside.py` had kept a
setting. Now it takes on a hum up to 300 Hz where a setting was kept for that pitch, and the app's phone step also
measures the higher hums it has heard. 300 Hz, because one measurement holds for only about 13 cm of head movement
there ([how far](2026-12-26_21-20_how_far_the_head_can_move.md)).

## Results

| Check | Result |
| --- | --- |
| Python, made-up Mac, 200 Hz (`tests/test_always_on_live.py`) | nothing tested without a kept setting; with one, the hum at the microphone drops more than 10 dB |
| App, made-up Mac and phone, 110 and 210 Hz (`quiet-replay --beside`) | 11.1 and 10.4 dB quieter at the phone with always-on playing what was kept |
| Python against app (`mac/parity.py`, eight scenarios, one with a kept 200 Hz setting) | all the same |

## Limits

The made-up room has no echoes and no head. What the ears get at 200 to 300 Hz is a guess until the phone step is run
for real: at 200 Hz the two ears can need very different settings
([measured](2026-12-27_22-45_200_hz_measured_at_the_ears.md)), and the check after measuring is at the phone only.
