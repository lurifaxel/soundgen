# Experiment: by ear at 100 Hz, the anti-tone ducks in and out

## Status
- `done`. 2026-12-27, 22:02 to 22:05 UTC. Run by the user; written afterwards from the saved run.

## Purpose
Try the app by ear after things had been moved.

## Method
100 Hz from the other Mac at volume 40. `python scripts/quiet.py --by-ear`, main at 8203400.
Run `runs/user/20261227-220244-426740`.

## Results
The user: "I feel like it ducks in and out of cancelling some times".

- The hum read -68 dBFS at the MacBook. The setting the user chose played the anti-tone 16 times (24 dB) as loud
  there as the hum.
- The app's timing of the hum was steady for the first 108 s, but for one 16 degree step.
- About 5 s after each of the three times the anti-tone was switched back on, the app retimed by 40 to 120 degrees
  in one to three steps. The last time it also moved the pitch by 0.05 Hz.
- No stop for a lost tone or a stall, and the speaker limit was not reached.

## Limits
The log does not show how much the follower turned the anti-tone down for a poor fit. That the retiming comes from
error in subtracting the app's own sound is inferred, not shown.

## Decision
`adapt`

## Conclusion
The app followed a hum it could not hear under its own anti-tone. The mode that plays without following starts only
below -70 dBFS, and this hum read just above it.

## Next Step
Also stop following while playing when the anti-tone would be many times the hum at the microphone.
