# Experiment: can always-on start from what the phone beside the head measured?

## Status
- `done` (simulation, and a look at one real measurement). Not yet run on a Mac.
- Start time: 2026-12-28 08:05 UTC. End time: 08:45 UTC.

## Purpose
`phone_beside` measures the spot where the phone lies; always-on only has a guess for a desk. How long does the
measured setting hold once the phone is no longer used?

## Method
`python -m noise_cancelling.simulate_phone_kept`: 100 made-up rooms, phone 20 cm beside the left ear, 5% error on each
measured level and path, strength 0.7. The setting is kept as so many times what cancels at the Mac. Then the head,
the Mac or the pitch changes. The head rows move only the head; the phone stays.

## Results
Median dB at the ears (negative is quieter) / share of rooms 1 dB louder or more.

| since it was measured | 100 Hz kept | 100 Hz guess | 150 Hz kept | 150 Hz guess |
| --- | --- | --- | --- | --- |
| nothing | -8.9 / 3% | -2.5 / 12% | -5.3 / 10% | -0.7 / 20% |
| head moved 10 cm | -7.6 / 4% | -2.2 / 15% | -4.6 / 13% | -0.6 / 24% |
| Mac moved 3 cm | -8.7 / 3% | -2.4 / 11% | -4.7 / 11% | -0.5 / 19% |
| Mac moved 10 cm | -7.9 / 4% | -2.5 / 12% | -2.7 / 18% | -0.6 / 19% |
| pitch 0.5 Hz higher | -8.7 / 7% | -2.3 / 12% | -4.4 / 12% | -0.9 / 19% |
| pitch 2 Hz higher | -4.2 / 15% | -2.3 / 11% | -2.2 / 30% | -0.8 / 22% |
| pitch 5 Hz higher | -1.6 / 33% | -2.5 / 18% | +0.4 / 43% | -0.7 / 24% |

- Head moves up to 10 cm and Mac moves up to 3 cm cost about 1 dB or less. A 10 cm Mac move costs 1 dB at 100 Hz
  and 2.6 dB at 150 Hz, still better than the guess.
- The Mac cannot tell that it has been moved from its own two speaker paths: they turn 2 to 5 degrees against each
  other whether or not it moved.
- The real measurement of 07:42 UTC (150 Hz): the spot needed 1.5 dB less than the Mac's own cancelling, at -172
  degrees. The desk guess is 5.0 dB more, at 42 degrees. So the guess was far off for that spot, and the Mac's
  microphone alone has nothing to correct it by.

## Changes
- `phone_beside` (and the window's beside mode) saves each tone's setting once its measurement has heard it quieter,
  and forgets it if a later check reads under 3 dB. Always-on recalls it at the next start.
- A saved setting is now used within 1 Hz of its pitch, not 2 Hz.
- The rehearsal checks that what is saved is what cancels at the fake desk's phone.

## Next
On the Macs, with the phone still in place: `phone_beside`, then always-on for a minute, and compare at the phone.
