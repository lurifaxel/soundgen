# Experiment: first real try with the phone lying by the noise

## Status
- `done`. 2026-12-27, 15:58 to 16:03 UTC. Run by the user; read from the saved run.

## Purpose
[Simulated](2026-12-27_15-35_phone_by_the_noise_as_the_microphone.md), a phone beside the noise follows it better than
the MacBook's microphone. Does it make a real hum quieter at the ears?

## Method
`sounds/machine-hum-120Hz.wav` from the other Mac at volume 60. `python scripts/phone_by_noise.py`, main at 60f17ad.
The ears were measured with the phone, the phone was laid by the other Mac, and space switched the anti-tones off and
on. Run `runs/live-ears/20261227-155810-446258`. Tones 102, 120, 153 and 240 Hz.

## Results
The user: "It did not work at all, couldn't tell the difference of on or off at all. Some slight crackling on the main
mac as well."

- **The anti-tones were hardly on.** Every "on" started the follower again: 3 s of silence and about 6 s of testing what
  the phone hears of the speakers. That left about 3, 4 and 6 seconds of following.
- **The measurement at the ears was poor.** Up to 30 to 104% of a reading was unexplained, and at 102 Hz, the loudest
  tone, 84 to 112% on several of them.
- **The phone was well placed.** By the noise it heard the tones 7 to 15 dB louder than at the ears.
- **What it hears of the anti-tones could not be measured.** The noise at the phone changed by 0.66 to 1.5 times
  between the two silent readings.
- **Predicted from what was played**, on the measured ears, last and longest period: 3 dB at 102 Hz, 11 to 13 at
  120 Hz, 8 at 153 Hz, 5 to 14 at 240 Hz. This is a calculation, not a measurement.
- **Limits and clocks.** No anti-tone reached the 0.06 ceiling. No blocks were dropped. In silence the phase between
  the phone and the Mac held (2 to 7 degrees of scatter).
- **Crackling.** In the second and third periods the anti-tones jumped in phase by up to 100 to 170 degrees between one
  setting and the next, several times per tone. This is worked out from the saved events. The cause is not known.
- The first measurement failed with "no calibration reading from the phone".

## Limits
No microphone at the ears while following. A few seconds of following each time. One run.

## Decision
`repeat`

## Conclusion
The run cannot tell whether following from a phone by the noise works: the anti-tones were on too briefly.

## Next Step
Keep the follower running while muted, so that off and on only mute. Find the cause of the phase jumps. Then repeat.
