# The phone beside the head, started from the Quiet window

Written afterwards. No real sound.

**Question.** Can the window go from always-on to the phone-beside-the-head mode with only the measuring as a break?

**Setup.** `user_mode/beside.py` (BesideEars turned into screens), `tests/test_user_mode.py -k beside` on the fake
desk with the fake phone, `tests/test_user_window.py` for the handover, `tests/rehearsal.py -n 4`.

**Result.** One measurement, then cancelling; space muted and unmuted. 24.7 s from start to quiet on the fake desk
(on the Mac expect 30 to 45 s). The window keeps always-on playing while the phone is scanned and put down.
All rehearsals passed. Found and fixed: the mode's `began` overwrote the user mode's start time and ended the run
with an error. Not tried: real sound, a real phone.
