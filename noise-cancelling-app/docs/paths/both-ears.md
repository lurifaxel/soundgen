# Path: cancel at both ears from the MacBook

Status: simulated, not built. Figures are from
[the ear simulation](../experiments/2026-12-23_05-05_simulated_ears.md), not from hardware.

## Can one speaker cancel at both ears?

Partly. One signal has one level and one phase to choose, and two ears to satisfy. That works
when both ears hear nearly the same wave:

- **at low frequency**, where the head is small next to the wave
- **when the noise is straight ahead or behind**, so that it reaches both ears alike

In simulated rooms, one signal aimed at both ears gives about 10 dB from 100 to 200 Hz, 7 dB at
300 Hz and 3 dB at 500 Hz. That is a limit from physics, so a better controller cannot beat it.

## Two signals

The MacBook has a left and a right speaker. Driven separately they can satisfy both ears: about
20 dB at 150 to 200 Hz and 13 dB at 500 Hz, with the head position known to 2 cm.

They cost output, because close together they partly work against each other. At 100 Hz and
below the speakers run out first, and two signals then do little better than one.

Today `play/players.py` puts the same signal on both channels.

## The problem that comes first

The canceller makes the *phone* quiet. In the simulation, that leaves the ears about as loud as
before: 0 to 3 dB better up to 150 Hz, and louder in more than half the cases from 200 Hz up.
Neither one signal nor two can be aimed at the ears until the app can work out what the ears
hear from what the phone hears.

## Open questions

1. How well can the sound at the ears be worked out from one phone microphone? From the phone
   plus the Mac's own microphone? The usual method is the *remote microphone technique*: measure
   once with a microphone at the ears, then predict from the fixed one.
2. How loud can each MacBook speaker play below 100 Hz? The simulator guesses.
3. Does the left and right separation in the simulation hold on a real MacBook on a real desk?

## Steps

| Step | Needs hardware | Done when |
| --- | --- | --- |
| 1. Simulate the ears for each way of aiming | no | done |
| 2. Simulate working out the ears' sound from fixed microphones | no | one method gives 10 dB at both ears at 200 Hz in the median room, or none does |
| 3. A controller for two speakers and two places | no | it reaches the simulated limit within 3 dB |
| 4. Separate left and right output | to confirm | each channel's path to the phone is measured apart |
| 5. Phone held at each ear in turn, anti-noise on and off | yes | reduction measured at both ears |

Step 5 with today's canceller is also the quickest check on this whole page.
