# Live mode against a moving phone (simulated)

## Status
- `done`. A made-up desk in made-up time, one tone at 100 Hz; nothing played or recorded.

## Purpose
Whether the phone by the ear can be the only measurement, with cancelling within seconds and no calibration,
while it moves (`noise_cancelling/live.py`, `scripts/live_cancel.py`).

## Method
The phone-feedback controller of `run_quiet.py` against `tests/test_live.py`'s desk: 0.5 s phone windows, 0.26 s
from command to sound, levels as for a room tone at volume 40. A move changes the noise's phase and the speaker
path's phase at the phone by up to 180 degrees over 1 to 30 s (28 moves). Levels are not changed, and there are no
echoes, so this says nothing about how many centimetres a move is.

## Results
- Quiet within 5 s of starting. A tone 0.01 Hz off with 3% noise per reading stays over 15 dB down.
- With the controller as `run_quiet.py` runs it, some moves ended in the anti-tone circling a few dB under the
  noise for good: the move had been taken for a wrong pitch.
- Trimming the pitch six times slower, and learning again when 5 of the last 8 readings are poor: every one of the
  28 moves ended at 15 dB or more (mean 29, noise-free readings). While moving, the mean was 12 dB.
- Through the real phone server and the sound callback (a made-up desk in real time): over 10 dB.

## Conclusion
Worth a live try. The sizes of the reductions are far better than a desk will give. Unknown on hardware: the time
to quiet over Wi-Fi, and how far the phone can move.

## Next step
A live run: `web_phone.py`, then `live_cancel.py`, with a 100 Hz tone, moving the phone slowly, then quickly.
