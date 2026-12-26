# Live mode that moves the quiet from the phone to the ears (simulated)

## Status
- `done` in the made-up rooms. Nothing played or recorded. Not tried on the Mac.

## Purpose
axel asked for live mode to track the ears with the camera, switch between "quiet at the phone" and "quiet at the
ears", and aim at one ear for debugging. Does the pieces' combination work, and what can the camera be worth?

## What was built
`live_cancel.py --ears` (`noise_cancelling/live_ears.py`): live mode at the phone, and at the ears the guided
run's own measuring and following (MacBook microphone only, camera re-aiming between measured head positions,
runaway guard). No new signal processing.

## Commands
```bash
python -m noise_cancelling.simulate_reaim --frequencies 100 150 200 --moved-cm 0 3 5 10 15 --reading-error 0.04 --place-error-cm 2
python -m pytest tests/test_live_ears.py
```

## Results
How much following the head is worth over keeping the aim (dB, median over both ears, 4% reading and 2 cm place error):

| Moved | Hz | keep | 3 positions | 5 positions | measured right there |
| --- | --- | --- | --- | --- | --- |
| 5 cm | 100 | 10.8 | 10.9 | 11.1 | 13.5 |
| 5 cm | 150 | 14.9 | 15.9 | 18.9 | 22.9 |
| 5 cm | 200 | 12.2 | 12.7 | 15.9 | 32.7 |
| 10 cm | 100 | 8.9 | 9.1 | 10.9 | 12.3 |
| 10 cm | 150 | 12.0 | 12.4 | 16.4 | 23.6 |
| 10 cm | 200 | 9.2 | 9.9 | 13.1 | 33.2 |

- 3 positions are not worth their holds; 5 gain about 4 dB at 150 and 200 Hz, and at most 2 dB at 100 Hz.
- In `test_live_ears.py` (the guided run's made-up room, 1% error): both ears gain over 10 dB; aimed at the left
  ear it keeps over 10 dB while the right one drops to about 3 to 5 dB. The command also ran end to end on the fake
  sound card and phone server, unattended.

## Decision
`tune`: try on the desk.

## Conclusion
The switching and the one-ear aim work in software. The open risk is unchanged: how long the quiet at the ears
holds on the real desk with only the MacBook microphone following. The made-up rooms do not show that.

## Next Step
`live_cancel.py --ears --unattended 180 --volume 55` with a 100, 150 and 200 Hz tone from the other Mac and the
phone left in place. Then axel, with the phone at each ear.
