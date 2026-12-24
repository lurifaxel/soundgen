# Experiment: what can be measured without a noise?

## Status
- `planned` on hardware. Checked on a made-up desk, 2026-12-24.

## Purpose
Answer questions 2 and 3 of [the first session](../first-test.md#what-the-first-session-should-find-out), and
whether the phone changes its microphone gain, with only the MacBook and the phone.

The slow gain control is the case the ear holds do not catch: up to
[9 dB louder](2026-12-23_14-00_check_after_fixes.md) in simulation.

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
None yet.

## Next Step
If the phone's gain holds, borrow a steady noise for [the first test](../first-test.md). If not, find a phone
microphone setting that holds before cancelling at the ears.
