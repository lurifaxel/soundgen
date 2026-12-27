# Experiment: by ear at 100 and 105 Hz, the sound ducking in and out

## Status
- `done`, both runs by the user; analysed from the saved logs. 2026-12-27, 22:02 to 23:00 UTC. Written afterwards.

## Purpose
Ordinary by-ear runs, after things on the desk had been moved.

## Method
`quiet.py --by-ear`, commit 8203400. Run 1: a 100 Hz tone, run `20261227-220244-426740`. Run 2: 105 Hz from a phone
speaker about 40 cm to the right, run `20261227-220607-844211`.

## Results
The user, run 1: "I feel like it ducks in and out of cancelling some times". Run 2: "Didn't work at all really".

Run 1:
- Steady while a slider was up (9 to 96 s, one 16 degree step).
- After each switch back on, the timing moved in big steps: -160, 139, 77, -161 degrees at 109 to 111 s, and likewise
  at 125 to 128 and 139 to 143, with a 0.05 Hz change of pitch.
- By then the anti-tone was 16 times (24 dB) the hum at the Mac's microphone (-68 dBFS). The "do not follow" mode
  started only for hums under -70 dBFS.
- No stalls, lost sound, speaker limit or silent rechecks in these steps.

Run 2:
- The Mac heard 105, 210 and 315 Hz. Only 105 was cancelled, at -73.5 dBFS. The overtones played on, and their
  levels were not logged.
- The first listen put the pitch 0.0025 Hz off. The hum had slipped 46 degrees by the first recheck, so the anti-tone
  drifted through the whole first slider step and then jumped 41 degrees.

## Cause
Run 1: the follower took what was left after subtracting its own sound for the hum. A path a few per cent off leaves
more than the hum itself. The same holds for the [200 Hz run at the ears](2026-12-27_21-40_200_hz_at_the_ears_needs_two_settings.md):
its anti-tone was about 4 times the hum at the Mac, and it played at changing strength and fell silent four times.

## Changed (by ear only)
- The hum is not followed while the anti-tone is more than 3 times it at the microphone, at any level of hum.
- Every run listens in silence before the first setting, and longer (up to 30 s) until the pitch is good to 0.0005 Hz.
- A correction is taken up at 8 degrees a second at most; a move over 60 degrees is taken for a misreading.
- With several tones, the loudest to ears up to 260 Hz is cancelled, all are logged with their levels, and the screens
  say when most of what is heard is in the others.

The logs hold no microphone readings, so run 1 could not be replayed. A test rebuilds it: an anti-tone 16 times the
hum, heard 20% and 17 degrees unlike the speaker test.

## Not built: a second and third tone
The window could ask after the first tone "Cancel the 210 Hz tone too?", start it from the table by pitch and offer
the same two sliders, keeping the first playing. About 30 s more per tone, and only for those who ask. The speaker
limit is shared between the tones, and the two sliders would have to check the sum.

## Limits
Simulation only. Ear mode (`first_run.py`), bed mode and always-on still follow while loud; they have no silent
rechecks to hold by. While not following, a drifting hum is only caught at a slider change.

## Decision
`tune`

## Conclusion
The ducking was the app retiming on its own leftovers.

## Next Step
100 Hz by ear again: the sound should change only when a slider or button does.
