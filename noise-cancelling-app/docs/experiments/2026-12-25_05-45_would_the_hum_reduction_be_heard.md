# Experiment: would a listener hear the reduction in the two recorded rooms?

## Status
- `done`
- Run time: 2026-12-25 about 05:35 to 05:45 UTC. Offline analysis of two earlier recordings; written after.

## Purpose
[The hum check](2026-12-25_05-40_hum_check.md) said removing every tone lowers the A-weighted level by
little. Is that the whole story, and can the person judge it by ear?

## Setup
- The 60 s recordings of [the hum](2026-12-24_22-02_unknown_hum_recording.md) and
  [the fan](2026-12-24_21-14_fan_reference_recording.md), both microphones.
- Tones removed by fitting sinusoids in 1 s windows and subtracting them: "realistic" is the 100 Hz tone
  10 dB down, "all" is every steady tone the hum check finds, gone. Throwaway scripts; nothing played.

## Results
Drop in level, dB (realistic / all):

| Recording | A-weighted | Unweighted, from 20 Hz | Unweighted, from 60 Hz |
| --- | --- | --- | --- |
| Hum, Mac mic | 2.2 / 2.6 | 5.2 / 6.7 | 6.3 / 8.5 |
| Hum, phone mic | 0.1 / 0.2 | 1.6 / 1.9 | 2.0 / 2.4 |
| Fan, Mac mic | 0.1 / 0.2 | 0.3 / 0.5 | 1.0 / 2.2 |
| Fan, phone mic | 0.0 / 0.0 | 0.1 / 0.2 | 0.2 / 0.5 |

Steady tones as a share of the power (Mac mic): hum 45% A-weighted, 79% unweighted from 20 Hz; fan 5% and 10%.

The 100 Hz tone against the other noise within its critical band (about 100 Hz wide), Mac / phone: hum
+7.7 / +5.9 dB, fan -4.0 / -4.8 dB.

## Conclusion
- One overall number does not say whether a tone is heard. In the hum room the 100 Hz tone stands well above
  the noise around it, so if it is audible at all, taking it down 10 dB should be noticed. In the fan room it
  is at the edge of being masked by the rush, so the difference is unlikely to be noticed.
- The absolute loudness is unknown: neither microphone is calibrated, and at 100 Hz hearing is insensitive, so
  a faint hum can be near the threshold.

## What makes the figures unreliable
- The phone recording's A-weighted level is mostly 4 to 20 kHz, 15 to 25 dB above the Mac's there. That is
  probably the phone microphone's own hiss, so its A-weighted figures say little. The Mac's microphone has
  hiss too, which in the quiet hum room may make the reduction look smaller than it is.
- The fan recording has its strongest line at 41.6 Hz, below where the tone finder looks and below what the
  MacBook speakers can play. The hum room has weak ones at 33 and 47 Hz.
- Neither microphone's bass response is known. The two agree within 5 dB on the 100 Hz tone, though not
  necessarily at the same spot.
- The recordings are one point in each room, not two ears, and the removal is cleaner than a real anti-tone.

## Sound files
In the project's private folder `hum-preview/` (never in git): 10 s from the Mac microphone, three versions per
room, the same gain (+34 dB) for all six, high-passed at 20 Hz.

## A listener's verdict (added 2026-12-25 09:24 UTC)
One listener, on headphones, knowing which file was which: the hum with the 100 Hz tone 10 dB down
(`hum-2`) is "slightly nicer", with a bass hum removed. Not blind, so it shows the difference can be noticed,
not how much it matters. Nothing was reported about the fan files.

## Next Step
The person listens. If the hum difference matters to them, milestone 1 on the hum room is worth it; the fan
room is a poor showcase.
