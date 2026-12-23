# Experiment: can either both-ears script still get louder than doing nothing?

## Status
- `done`, in simulation only. Code: main at a40b650 (speaker cap 0.06, follower wait 0.3 s).
- Date: 2026-12-23.

## Purpose
An independent check of the runaway fix, before anything is played through real speakers.

## Method
`run_ears.py`'s session and the guided `first_run.py`, in the rehearsal room with real-hardware
faults added one at a time: 100, 200 and 300 Hz, 6 rooms per case, noise at test-tone level
unless said. The sizes of the faults are assumptions. The harness was not kept. "Louder" is the
level at both ears with the anti-tones on against off, in the worst 2 seconds.

## Results

No longer louder, except by 3 dB or less at the worst: delay up to 400 ms, a lost block of audio
in or out, volume changed by 3 or 6 dB, speaker paths changed by 10 or 30%, separate microphone
and speaker clocks, the Mac microphone adjusting its gain or suppressing noise, speaker
compression. Several of these now end with almost no reduction rather than a good one.

Still louder:

| Case | `run_ears.py` | `first_run.py` |
| --- | --- | --- |
| Phone microphone adjusts its gain while measuring | 8 to 11 dB louder, every room | the same in simulation |
| Speakers add harmonics of one tone onto the next (10 to 30%), worst room | 6 to 20 dB | 6 to 16 dB, then usually stops |

A milder phone gain control (30% of a level change undone, not 70%) did not get louder.

`first_run.py` records on the phone with `voice_recognition`, for which Android asks phones to
leave automatic gain off. That is not measured on this phone. `run_ears.py` uses the phone's
default microphone source. How much the MacBook speakers distort is not known.

The guided run also left the anti-tones playing, uncorrected, while it waited for the phone to
be moved. It now silences them.

## Decision
- `promote`: try `first_run.py` on hardware with a quiet noise. Hold `run_ears.py`.

## Conclusion
`first_run.py` is reasonable to try; the cap bounds how loud the speakers can get. `run_ears.py`
needs the phone recording with `voice_recognition` and another check.

## Next Step
On hardware, look for harmonics at the MacBook microphone and for the phone's level holding
steady during the ear holds.
