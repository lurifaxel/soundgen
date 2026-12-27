# Experiment: four settings on "no", and what holds back the other hums (simulated)

## Status
- `done`. Cloud container; nothing played or recorded. 2026-12-27, about 18:12 to 18:30 UTC.

## Purpose
[One answer doubled the hums faded](2026-12-27_19-00_getting_more_from_the_start_guess.md). Let "no" move on to the
next setting, and see what keeps the rest from being faded.

## Method
The same 190 home recordings, made-up rooms and made-up listener (notices 1.5 dB):
`python -m noise_cancelling.simulate_start_guess --recordings recordings/*/*.mp3`. Each recording is counted under the
first thing that is true of it, on 8 s of it. A perfect setting is one that removes the tone entirely.

## Results
Settings 0, +90, -90 and 180 degrees from the profile, tried in turn:

| Way | Per 100: tone 3 dB fainter | Louder | Whole sound 1 dB(A) quieter |
| --- | --- | --- | --- |
| each at full strength | 17 | 0 | 2 |
| each at half strength, the one heard quieter then in full | 18 | 0 | 2 |
| perfect setting | 35 | 0 | 6 |

Per 100 recordings:

| | Recordings |
| --- | --- |
| faded (four settings) | 18 |
| a clear steady tone at 90 to 160 Hz, but the setting is wrong | 17 |
| no tone at all, only rush or other sound | 21 |
| a steady tone, but buried in the other sound | 16 |
| clear tones only above 160 Hz (9 up to 250 Hz, 9 higher) | 18 |
| tones that wander or come and go | 8 |
| clear tones only below 90 Hz | 2 |

- The speaker limit cannot be counted: a recording does not say how loud the room was. In real runs it was met once,
  at 100 Hz with the player at 60.
- A perfect setting fades 35 of 100 in today's range, and 45 up to 250 Hz.

## Reading
A better setting is still the largest thing this method can fix: 17 of 100 in range, and some of the 9 just above it.
But even perfect it makes the whole sound noticeably quieter for only 6 of 100: for most homes the sound is mainly
rush, which a tone method does not touch.

## Changed
"n" now moves a hum on to the next setting (fading in anew), and leaves it after the fourth, or at once if it had a
"y". Settings are
tried at half strength.

## Limits
Made-up rooms and listener. A listener may not notice 1.5 dB, and four tries take their patience.

## Next Step
A real hum in two places with `scripts/always_on.py`, noting which of the four settings gets the "y".
