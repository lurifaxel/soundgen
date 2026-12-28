# Experiment: the Quiet window's phone-beside path on the real Mac

## Status
- `done`. 2026-12-28, 08:06 to 08:14 UTC. Run unattended; written from the saved results.

## Purpose
Does "Put the phone beside your head" in the window work on the real Mac, and what does it cost and give?

## Method
The window's own code, not shown on screen, with its buttons pressed by a script: always-on starts, "Put the phone
beside your head", "It's there", off and on. A 120 Hz tone from another Mac; the phone where the head usually is.
Three runs.

## Results
- Reaching "quiet" beside the head worked three times; the cancelling was interrupted 30, 42 and 22 s.
- Run 3, quieter at the phone than with the anti-tone off: always-on alone -1.5 dB, phone beside 8.6 dB, after off
  and on again 8.9 dB.
- Runs 1 and 2: the mode then listened in silence, and the window stayed on "Listening" with no buttons for as long
  as it was watched (19 and 100 s), although the sound side had gone on to cancel after 34 s.
- Run 1 had four stall messages during always-on; runs 2 and 3 none.

After the fix (PR 399, 08:23 to 08:27 UTC), two more runs, both through the listening path:
- The window left "Listening" for its quiet screen after 34 s. "Turn off" and on worked after it. At the phone against
  the anti-tone off: phone beside 9.5 dB, after off and on 9.3 dB, always-on alone -1.5 dB. No stalls.
- "Turn off" pressed while it listened showed "Quiet is off" at once and no app process was left.

## Limits
One tone and spot. Off and on was reached in one run. Nobody saw or clicked the window.

## Decision
`adapt`

## Conclusion
The path works and gives most of what phone beside gives. The window gets stuck on "Listening" when the mode has to
listen: `BesideSession.heard_words` does not turn the line that follows into the "quiet" screen.

## Next Step
Fixed and run again. Next, someone tries it in the shown window.
