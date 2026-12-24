# Experiment: what can be measured without a noise?

## Status
- `done`. Checked on a made-up desk, then run once on the MacBook and phone.
- Start time: 2026-12-24:18-57-56 UTC (the hardware run)
- End time:   about 2026-12-24:19-09 UTC

Time was mostly waiting for the person between the four parts; the parts themselves were not timed.

## Purpose
Answer questions 2 and 3 of [the first session](../first-test.md#what-the-first-session-should-find-out), and
whether the phone changes its microphone gain, with only the MacBook and the phone.

The slow gain control is the case the ear holds do not catch: up to
[9 dB louder](2026-12-23_14-00_check_after_fixes.md) in simulation.

## Hypothesis
With only the MacBook and phone, the delay, the speakers, the phone's gain and the paths to each ear can
be measured in a quiet room.

## Control
The same desk, Mac, phone and volume throughout.

## Variable
Which speakers play, how loud, and where the phone is.

## Primary Metric
Whether the phone's gain holds when the sound gets louder, in dB.

## Stop Condition
Four parts; a part with a disturbance is repeated.

## Setup
- Device(s): MacBook speakers and microphone, Pixel phone on USB. No JBL speaker, no camera.
- Signal type: sweeps and steady tones. Nothing is cancelled.
- Anti-noise settings: MacBook speakers, Mac volume 100, amplitudes 0.02 and 0.06.
- Commit hash: `11a1dbc` (the hardware run).
- Hardware check: the setup ended `"ok": true` after the phone was unlocked.

## Expected Failure Mode
The phone or the speakers are not heard, or the room is too loud to tell.

## Artifacts
- `runs/sessions/20261224-185756-487921/`

## Method
[The quiet-room test](../quiet-test.md). A weak 260 Hz tone plays unchanged while a 610 Hz tone comes for
a while and goes, and both microphones follow the weak one. Tones and harmonics keep 10 Hz from the
multiples of 50 Hz.

## Results on the made-up desk
One fault at a time. The sizes of the faults are assumptions.

| Fault | Reported |
| --- | --- |
| None, with room hiss from 0.00002 to 0.001 of full scale | everything fine (4 seeds at 0.001) |
| None, hiss at 0.004 | gain "not clear", rest fine |
| Phone gain undoes 70% of a change, over 5 s | phone gain, -9.9 dB |
| The same, over 0.2 s | phone gain, -9.5 dB |
| Undoes 10%, over 5 s | phone gain, -1.3 dB |
| Mac microphone gain, 70%, over 5 s | Mac gain; also a speaker change, marked as possibly the microphone |
| Speakers compress above 0.03 | speakers, 29% change |
| Speakers add a second harmonic | 13% harmonics |
| Delay jumps by 10 ms | 480 samples |
| Microphone clock 5 parts in a million fast | not steady, 29 samples |

## Shorter version, 2026-12-24 10:45
Four minutes of quiet was too much for a home. Now about 55 s in real time against fake devices, in four
parts that each wait for Enter. Speakers play two at a time, at two levels instead of three. The gain stages
are 6, 10 and 5 s instead of 10, 20 and 10. An ear hold keeps the phone listening while the tones change.

On the made-up desk each fault above is still reported. A gain that undoes 10% of a change over 5 s shows as
-1.0 dB (before: -1.2), and 70% over 5 s as -9.1 dB (before: -9.9). A gain much slower than 10 s would show
only partly. Someone talking during the speaker tones is noticed, and that part alone is repeated.

## Run Command
```bash
python scripts/prepare_phone_testbed.py
python scripts/quiet_test.py
```

## Results on hardware
One run on 2026-12-24, 19:57 (UTC+1), code `11a1dbc`, volume 100, all four parts done with none repeated.
Everything here is measured. Session `runs/sessions/20261224-185756-487921`.

| What | Result |
| --- | --- |
| Delay | 192 ms (the sound system said 259 ms). 30 ms longer at the end, see [delay and stalls](2026-12-24_19-10_delay_and_stalls.md) |
| Speakers, played at 0.06 against 0.02 | change by 6 to 25%, most at 210 Hz right; 0.7 to 2.4% harmonics |
| Gain: weak tone while the loud one plays (+9.6 dB) | phone -1.1 dB, Mac -1.0 dB; just after, -0.3 and -0.6 dB |
| Ears, share of readings unexplained | left 5%, right 7%; worst at 110 Hz (12% and 19%) |
| Lost audio flags | none |

The two microphones dipped by about the same amount, so the report blames the speakers and not the
phone's gain. The right ear was recorded after the delay jumped, so its phases carry the extra 30 ms
and cannot be compared with the left ear's without correcting for it.

The phone's recordings were not copied into the session while it ran: a phone server left running from
another copy of the code saved them there. They were copied in afterwards and the results worked out
again. Setup now restarts such a server.

The only steady tone found in the quiet stretches was 100 Hz at about -86 dBFS. That it is mains hum is a
guess.

## Decision
- `promote`: the phone's gain holds well enough to cancel at the ears.

## Conclusion
The setup can be used for cancelling: the ears measured well. The speakers hold back a little when loud.

## Next Step
Cancel a steady tone at the ears: see [the first cancelling run](2026-12-24_20-05_first_cancelling_run.md).
