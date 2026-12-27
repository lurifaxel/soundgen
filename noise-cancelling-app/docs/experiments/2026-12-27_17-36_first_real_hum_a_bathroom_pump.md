# Experiment: the app on a real hum, a bathroom pump

## Status
- `done`. 2026-12-27, app open 15:36:03 to about 15:38 UTC. Run by the user; read from the saved run.

## Purpose
The first hum the app did not play itself. Does it find it, and is the quiet noticeable?

## Method
`quiet.py --first-time` on the main Mac in the bathroom, volume 70, phone held to each ear. Run
`runs/user/20261227-153603-088564`. Turned off and on four times after "quiet".

## Results
The user: "Done. Did work a little bit, but not as well as with the test tones. I could hear it working but just barely"

- Found 100.0 and 200.0 Hz. Quiet 47 s after starting (phone at the left ear at 24 s, right at 32 s).
- At the Mac: -61 and -82 dBFS. At the phone: 100 Hz -80 and -79 dBFS (left, right), 200 Hz -84 and -91, each
  about 30 dB above the pitches next to it.

| Ear | Measured on/off, 100 / 200 Hz | Unexplained in the fit | Modelled for both ears at once, 100 / 200 Hz |
| --- | --- | --- | --- |
| Left | 13 / 7 dB | 7% / 9% | 20 / 12 dB |
| Right | 16 / 18 dB | 5% / 9% | 21 / 5 dB |

- No tone left out. Good fits, unlike this afternoon's test hum (48 to 116%).
- While on, the 100 Hz anti-tone held one size (0.0063 and 0.0069 of full scale, limit 0.06). The 200 Hz one moved
  by about two times. No tone silenced, no stall, no safety stop.
- The head was up to 16 cm from where the ears were measured, mostly within 5 cm of the measured area.
- How loud the Mac heard its anti-tones is not saved in this run, and the log cannot show whether their timing
  wandered.

### How much the whole sound could drop
From the 2.4 s phone take at each ear (A-weighted; it includes the moment the test anti-tones sounded):

| Ear | Share at 100 Hz | at 200 Hz | Best drop with both gone | With the modelled reductions |
| --- | --- | --- | --- | --- |
| Left | 14% | 39% | 3.3 dB | 3.1 dB |
| Right | 25% | 11% | 1.9 dB | 1.7 dB |

## Limits
Short takes, and a phone microphone that is not calibrated and adds its own noise to "the rest". No on/off reading
while using it.

## Decision
`promote`: a real hum is cancelled audibly.

## Conclusion
It works on a real hum, faintly. What limits it most here is that much of what is heard is not the two tones: even
removing both completely takes only 2 to 3 dB off the whole sound. The pump is also quiet to begin with.

## Next Step
A louder real hum (a fridge or a fan), with the Mac near it. Save the Mac's speaker paths and the following's
corrections, so that wandering can be seen afterwards.
