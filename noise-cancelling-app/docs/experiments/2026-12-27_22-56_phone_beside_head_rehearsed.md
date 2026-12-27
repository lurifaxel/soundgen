# Experiment: one command for the phone beside the head, rehearsed

## Status
- `done`. Software rehearsal; nothing played or recorded.

## Purpose
Make the real try of [the phone beside the head](2026-12-27_22-50_phone_as_extra_mic_one_tone.md) as few steps as it
can be, and find faults before axel.

## Method
`scripts/phone_beside.py`: ear mode with one measurement, where the phone lies, then cancelling at 0.7 strength while
the MacBook follows the noise. `tests/rehearsal.py -k beside`: the real app and phone server on the made-up desk.

## Results
- One Enter, one measurement (37 dB quieter at the phone's spot in the made-up desk, at full strength), cancelling
  22 s after start, off and on by space, `q`.
- On the Mac, expect 30 to 45 s after Enter: tonight's speaker test took about 20 s, and an ear step about 12 s.

## Limits
The made-up desk has no real echoes and the phone's page was already open. The MacBook still follows while its own
anti-tone may drown the tone there, which failed at 100 Hz tonight
([by ear](2026-12-27_23-10_by_ear_at_100_hz_ducks_in_and_out.md)). The app's decibels are at the phone, not the ears.

## Decision
`keep`

## Next Step
axel tries it on one steady tone and says what off and on sounds like.
