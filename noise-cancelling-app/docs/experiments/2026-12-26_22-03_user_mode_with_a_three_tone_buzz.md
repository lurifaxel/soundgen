# Experiment: the one-button mode with a buzz of three tones

## Status
- `done`, simulated only, 2026-12-26. Nothing played.

## Purpose
axel wants to try `sounds/buzz-150Hz.wav` (150, 300 and 450 Hz) in the one-button mode, without a terminal. Does its
flow hold with three tones? See [axel's ear mode try](2026-12-26_21-48_axel_three_tone_buzz_at_the_ears.md).

## Method
`python -m pytest tests/test_user_mode.py -k buzz`: the user mode's sound side on the fake desk, tones in the
proportion 1, 0.5, 0.3, no camera. A first start, a second one without the phone, and a third one opened before the
buzz is on.

## Results
All three go through: two ears held and quiet at about 32 s on the first start (seconds of the fake desk, without a
person), quiet with nothing asked on the second (18 s), and the third waits and starts when the buzz comes. All three
tones are taken. Nothing in the flow needed a change.

The holds' misfit was 0.38 and 0.57 here, without any warning, much as axel's 0.48 and 0.43.

Run again after ear mode began taking fainter tones and leaving out those that do not get quieter (PR 256): the
tests pass, and all three tones are kept, each over 30 dB on the fake desk.

## Limits
The fake desk keeps every tone well above ear mode's floor; at axel's, 450 Hz was under it. If the number or the
loudest of the tones heard differs between starts, the saved measurement may be refused and the phone asked for:
seen in the code, not in this run.

## Decision
`keep`

## Next Step
axel tries the buzz from `Quiet.command`.
