# Experiment: 200 Hz measured at the ears with the phone

## Status
- `done`. 2026-12-27, 21:40 to 21:44 UTC. Run by the user; read from the saved run.

## Purpose
The by-ear slider kept failing at 200 Hz. Can the phone at the ears do it, and what does it show about why?

## Method
200 Hz from the other Mac at volume 35. `first_run.py --no-camera --debug --max-tones 1 --listen --listen-rounds 0`
over Wi-Fi, main at 2028eaf. Session `runs/sessions/20261227-214028-208800`.

## Results
| Ear | Quieter, measured | Predicted | Verdict |
| --- | --- | --- | --- |
| left | 10.8 dB (readings 8 to 14) | 11.9 dB | passes 6 dB |
| right | 9.3 dB (readings 5 to 24) | 15 dB or more | too close to call |

**The two ears need very different settings.** With one command to both speakers, as the slider does, and counted
against what cancels at the MacBook's microphone:

| Ear | Level | Timing |
| --- | --- | --- |
| left | +6.3 dB | +159 degrees |
| right | +8.4 dB | +62 degrees |

The right setting for one ear makes the other 2.6 to 4.7 dB louder. The calibrated run drives the speakers
separately, nearly opposite to each other.

The tone was faint: -65 dBFS at the MacBook. The anti-tones ran at 95% of the speaker limit and reached it while
listening.

## Limits
One run, one spot. The right ear's readings scattered and the noise there had moved 2.4 dB since its hold. What the
user heard was not noted.

## Decision
`keep`

## Conclusion
At this pitch and spot no single slider setting can quiet both ears, which explains the by-ear runs. Measuring each
ear can.

## Next Step
Give the by-ear mode a second control for the balance between the speakers, or have it fall back to the phone when
the slider cannot help. Check how often the ears differ this much at other pitches and spots.
