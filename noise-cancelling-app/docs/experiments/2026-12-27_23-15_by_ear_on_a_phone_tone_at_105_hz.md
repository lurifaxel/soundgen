# Experiment: by ear on a tone from a phone at 105 Hz

## Status
- `done`. 2026-12-27, 22:06 to 22:09 UTC. Run by the user; written afterwards from the saved run.

## Purpose
Try the app with a noise from a phone instead of the other Mac.

## Method
An online tone generator at 105 Hz on a phone, about 40 cm to the user's right. `python scripts/quiet.py`, then "no
phone" when asked for the phone at the ear. main at 8203400. Run `runs/user/20261227-220607-844211`.

## Results
The user: "Didn't work at all really".

- The MacBook heard 105, 210 and 315 Hz. By ear cancels one tone, so only 105 Hz was played against.
- 105 Hz read -73.5 dBFS, so the app held its anti-tone without following while playing.
- The anti-tone reached about 18% of the speaker limit.
- The held timing was 46 degrees off at the first recheck, after the first slider step, and 5 degrees at the next.

## Limits
The levels of 210 and 315 Hz were not saved, and no raw sound, so nothing is known about 420 Hz. What the user
heard at the ears was not measured.

## Decision
`repeat`

## Conclusion
The overtones were there and were not cancelled. That they are most of what was heard is likely for a phone's small
speaker, but not shown.

## Next Step
Save each found tone's level. Offer the other tones after the first, or say when overtones are strong. Test with a
clean tone to separate the two causes.
