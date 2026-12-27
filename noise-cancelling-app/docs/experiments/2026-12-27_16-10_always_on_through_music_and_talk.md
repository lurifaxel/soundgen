# Experiment: keeping a hum quiet through music and talk (simulated)

## Status
- `done`. Cloud container; nothing played or recorded. 2026-12-27, about 16:05 to 16:45 UTC. Written after the runs.

## Purpose
axel: "The app shouldn't stop for music or talking, it should just cancel out whatever it thinks it can cancel
out." Replaces the pauses of [the first version](2026-12-27_15-50_always_on_with_no_calibration.md).

## Method
`always_on/follow.py` keeps each hum as a pitch, level and timing. Every half second it takes a new reading,
trusted by how little else sounds at the pitches 6 to 12 Hz away, so gaps in other sound count most. With no good
reading it carries on and grows less sure, and fades when too unsure. A new tone is taken only after 16 s at one
level and timing.

`python -m noise_cancelling.simulate_always_on_through recordings/*/*.mp3`: 67 recorded home hums with a steady
tone at 90 to 160 Hz, 30 s alone and then 60 s with `flite` speech or made-up music (bass, melody, chords of 2 to
8 s) at +0, +10 and +20 dB against the whole recording. The ears are taken to need what the app guesses, off by
1.2 times and 0.3 rad (about 10 dB of quieting at best), so this shows the following, not the guess.

The follower's settings were chosen on these recordings (34 of them), so its figures are a little flattering.

## Results
47 of 67 recordings had a tone taken after 30 s alone (50 of 77 tones). At those, per second:

| Over the hum | dB at the tone | 3 dB quieter | 1 dB louder | 3 dB louder | Notes chased |
| --- | --- | --- | --- | --- | --- |
| nothing | -5.2 | 86% | 3% | 2% | 0 |
| speech +0 / +10 / +20 dB | -4.9 / -4.4 / -3.3 | 84 / 78 / 66% | 3 / 3 / 2% | 2 / 2 / 1% | 0 |
| music +0 / +10 / +20 dB | -4.9 / -4.5 / -4.3 | 83 / 81 / 78% | 3 / 4 / 3% | 2 / 3 / 2% | 0 |
| Mac's music taken off first (to -20 dB) | -5.2 / -5.0 / -4.9 | 85 / 85 / 83% | 3% | 2% | 0 |
| reading each second afresh, speech | -4.3 / -2.4 / +0.6 | 89 / 79 / 60% | 6 / 12 / 29% | 5 / 9 / 24% | 0 |
| reading each second afresh, music | -4.9 / -3.5 / -1.4 | 90 / 85 / 76% | 5 / 9 / 16% | 4 / 7 / 14% | 0 |

- A hum that stops under music at +10 dB: the anti-tone is gone within 3 s in every case (median 1 s).
- An hour each of speech and of music with no hum (20 runs of 3 minutes): no tone taken.
- **A new hum while something is already playing is often missed.** Within 60 s, of 67 recordings: 50 alone, 28
  and 13 under speech at +0 and +10 dB, 31 and 15 under music. Weighting the gaps while taking a tone on added one
  or two and took one note, so it was not kept.

## The Mac's own music
Worth 0.3 to 0.7 dB at the tone. Not worth capturing the system's sound and measuring how the room colours it.

## Dips at the Mac's microphone
Where the microphone hardly hears a pitch, the guess scaled to it is far too weak
([200 Hz at axel's desk](2026-12-27_18-40_why_200_hz_barely_cancelled.md)). `decide.in_a_dip` leaves a tone alone
when both speakers together reach the microphone 12 dB less than at the pitches around. The made-up rooms have no
such dip, so this is only unit-tested. It does not see one speaker alone being weak, or a dip in the noise itself.
By the 200 Hz figures (ears needing 10 to 12 dB more, 35 to 80 degrees off), a missed dip gains 0 to 2 dB and
harms nothing.

## Empty chair
Still goes quiet after 10 s. It costs 5 s of fading back in: the hum is followed all along.

## Limits
Made-up speech and music; real music has longer notes, and a drone of 16 s or more would be taken for a hum.
The microphone hears its own anti-tones exactly as the speaker test said. No head movement, no sound stalls.
Not wired to real sound.

## Decision
`promote` into the simulated app.

## Next Step
A live version, when wanted: speaker test, camera, the existing speaker limits and runaway stop.
