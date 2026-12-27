# Always-on as the window runs it, on the fake desk

Written afterwards. No real sound.

**Question.** Does `scripts/always_on.py --ui --minutes 525600 --no-camera`, the command the Quiet window now starts,
say what the window needs, and end on Ctrl+C?

**Setup.** The script as a subprocess, its sound devices replaced by `tests/fake_desk.py`, its volume calls by
nothing. 60 s, then SIGINT.

**Result.** It said starting, listening, cancelling (150 Hz; predicted 4 dB, then 10 dB and "is it quieter?"),
with the slider button offered. It ended at once on SIGINT, exit 0, report saved, `RESULT: PASS`. The dB figures
are its own predictions on a made-up desk, not measurements. Not tried: the window with real sound on the Mac,
and the handover to phone or sliders with real devices.
