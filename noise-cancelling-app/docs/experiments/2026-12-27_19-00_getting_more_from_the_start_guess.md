# Experiment: what would let always-on fade more hums with no calibration? (simulated)

## Status
- `done`. Cloud container; nothing played or recorded. 2026-12-27, about 17:50 to 18:25 UTC.

## Purpose
With only the starting guess, simulation faded about 8 of 100 recorded home hums. What raises that most?

## Method
`python -m noise_cancelling.simulate_start_guess --runs ear-data/*/2026* --recordings recordings/*/*.mp3`
(project files: 190 home sounds; 34 tones measured at axel's ears). Errors as in
[the always-on note](2026-12-27_15-50_always_on_with_no_calibration.md): 100 made-up rooms per tone, following taken
as perfect. The made-up listener notices 1.5 dB of loudness. "Fainter" is the loudest tone 3 dB fainter to both
ears; "whole" is the whole sound in dB(A).

## Results
Per 100 recordings, 90 to 160 Hz (up to 250 Hz in brackets):

| Way | Tone fainter | Tone louder | Whole 1 dB quieter |
| --- | --- | --- | --- |
| passive, half strength (today, before a "yes") | 6 (8) | 0 (6) | 1 (1) |
| passive, full strength | 13 (12) | 2 (12) | 2 (2) |
| asked once "quieter?" | 14 (15) | 0 (0) | 2 (3) |
| up to 2 settings tried | 15 (14) | 0 (0) | 2 (3) |
| up to 4 settings tried | 17 (18) | 0 (0) | 2 (3) |
| measured and followed (ceiling) | 35 (45) | 0 (0) | 6 (14) |

At axel's desk every asking way fades 91 of 100 tones and makes none louder, against 41 at half strength.

- **One answer is the big step.** It doubles the number. More settings add 3 more for up to three more questions.
- **What was found at one hum must not be used at another.** A setting found at 100 Hz, used at 120 or 150 Hz of the
  same hum, made it 3 dB louder in 26 to 34 of 100 rooms (the guess: 6 to 8). For a later hum from another place, 22
  (the guess: 4).
- **The Mac can partly tell where the guess is good, silently.** From how the speakers reach its microphone at pitches
  around the tone, the quarter of rooms it rates highest had a 3 dB gain in 53 of 100, against 29 of all. Fitted and
  tried on made-up rooms only, whose echoes are simpler than a real room's, so it is not built.
- **A wider band is only safe with the question:** passive up to 250 Hz makes 6 to 12 of 100 louder.
- The half-strength number is 6 here, not 8: the guess is now the table by pitch. In made-up rooms at 100 Hz the old
  5 dB and 40 degrees did better (28 against 19 rooms of 100 faded); at axel's desk the table does. The table stays:
  it is the measured one.

## Changed
Always-on already took a "yes", but then played every hum, also later ones, at full strength. A yes now counts for
the pitches playing when it is given (`decide.AlwaysOn.confirmed`), and the line shown for a new hum asks for it.

## Not built
Trying other settings on "no"; rating the guess from the Mac's microphone; 160 to 250 Hz behind a question.

## Next Step
With a real hum and `python scripts/always_on.py`: note whether y or n is deserved, on a few hums in two places.
That says whether real rooms are as hard as the made-up ones.
