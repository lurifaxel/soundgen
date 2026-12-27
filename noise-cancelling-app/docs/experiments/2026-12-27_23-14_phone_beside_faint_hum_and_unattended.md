# Experiment: the phone beside the head with a faint hum, and with nobody there (rehearsed)

## Status
- `done`. Software rehearsal; nothing played or recorded.

## Purpose
[The one-command try](2026-12-27_22-56_phone_beside_head_rehearsed.md) still followed the noise while its anti-tone
could drown it, which made [by ear at 100 Hz](2026-12-27_23-10_by_ear_at_100_hz_ducks_in_and_out.md) duck in and out.
Close that, and let it run unattended.

## Method
- Where the MacBook hears the tone under -70 dBFS, or the anti-tone is over 3 times it, listen in silence, hold that and
  listen again every 60 s, with the by-ear mode's own code (now in `solve/steady_follow.py`).
- `--yes`: no prompts; the drop at the phone is measured off against on; a `RESULT` line ends the run.
- `tests/rehearsal.py -k beside`, the tone at the MacBook set to -68 dBFS for the unattended case.
- Phone page: read the code, and left it running in headless Chromium against the real server.

## Results
- Faint hum: held from silence, rechecked, over 6 dB quieter at the made-up phone in every check, `RESULT: PASS`.
  All 9 rehearsals and 124 tests of the by-ear, ear and following code passed.
- Phone page, 11 minutes in Chromium: still streaming, server memory flat at 57 MB. The page asks the screen to stay on
  and asks again when it comes back to the front; the server keeps 10 s of sound. No timer or limit ends it.

## Limits
The made-up desk has exact speaker paths, so the duck itself is not reproduced, only that the noise is not followed.
No real phone: that it keeps its screen on for an hour (low power mode may refuse) is not checked. A held tone that
wanders between rechecks is not corrected, and each recheck is some seconds of silence.

## Decision
`keep`

## Next Step
axel tries it; then unattended runs with the phone left at the head's usual place.
