# Experiment: the user mode from start to quiet, on the fake desk

## Status
- `done`, simulated only, 2026-12-26. Nothing played. Not yet tried on the Mac or with a real phone.

## Purpose
axel asked for a mode that does exactly what a user would get, with as little to do as possible. Does the whole
sound side run through for a new user, and again later without the phone?

## Method
`python -m pytest tests/test_user_mode.py`: the real engine (`noise_cancelling/user_mode/run.py`) on the fake sound
card, phone server and phone of `tests/fake_desk.py`, no camera, a made-up person who does what each screen says
at once. Hum at 150 and 300 Hz.

## Results

| Start | Screens | Asked of the user | Seconds to quiet |
| --- | --- | --- | --- |
| first | listening, found, testing, left, right, put down, quiet | 3 (two ears, put down), no retries | 37 |
| second, phone switched off | testing, quiet | nothing | 22 |

The measurement said 36 and 37 dB quieter at the two ears. That is the fake desk, not a room.

## Limits
The seconds leave out what a person takes: scanning the code, tapping Start, moving the phone. The fake phone does
not stream, so each ear includes an upload. Without the camera there is one more button per ear than a user with it
gets. The window was only drawn and clicked in a test, not run against a real phone.

## Decision
`tune`: try on the Mac.

## Next Step
axel double-clicks `Quiet.command`; `runs/user/<time>/report.json` then says how long it took and what was asked.
