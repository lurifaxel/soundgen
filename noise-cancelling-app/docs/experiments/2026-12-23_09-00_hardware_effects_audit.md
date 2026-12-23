# Experiment: what real audio hardware does that the made-up rooms leave out

## Status
- `done`, in simulation and by reading code and documentation. Nothing measured on hardware.
- Date: 2026-12-23.

## Purpose
The simulated rooms are kind. Which real effects would break cancelling at the ears?

## Method
`cancel_at_ears` in a changed rehearsal room (39 rooms, 100, 200 and 300 Hz, 1 cm head movement,
60 ms delay), one effect at a time. The sizes of the effects are assumptions, except the speaker
limiter, fitted by eye to `runs/quiet/20261222-185219`. The scripts were not kept. Baseline: 28 dB
at the median room.

The reason behind most of it: the anti-tones reach the MacBook microphone about ten times louder
than the noise, so a small error in the assumed speaker path looks like a large change in the noise.

## Results

| Effect | How likely | Simulated result |
| --- | --- | --- |
| Speakers compress when driven hard | likely; the saved runs show it | noise four times as loud: 3 dB; cap 0.03 instead of 0.12: 17 dB |
| Lost audio or a jump in delay | rate unknown | runs away (-20 dB) |
| Volume, lid or an object changed during a run | likely by accident | +3 dB volume: -25 dB; paths 5% off: 8 dB |
| MacBook microphone adjusts its gain or suppresses noise | unknown | undoing 10% of level changes: 5 dB |
| Microphone and speakers on separate clocks | unknown | 1 part in a million apart: -12 dB |
| Round trip over about 120 ms | possible | runs away unless the follower waits longer |
| Bass harmonics added by macOS on the hum's own tones | size unknown | 3% of the tone: 14 dB |
| Phone adjusts gain or suppresses noise | unlikely on this phone | 10%: 14 dB |
| Phone clock drift | certain | handled |

Not verified: whether macOS microphone modes reach a plain recording, the clocks, how often audio
is lost, the real delay, and the speakers' limiter.

## Decision
- `promote`: detect what cannot be prevented.

## Conclusion
The guided run now silences runaway anti-tones, compares the speaker paths at twice the level and at
the end, counts audio problems, notes delay and volume, and records on the phone with
`voice_recognition`. The anti-tone cap and the follower's wait are changed in `ear_session.py`.

## Next Step
On hardware, look first at `speaker_level_change`, `speaker_change`, `audio_problems` and the
`audio_latency` event of the first session.
