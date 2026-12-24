# Path: cancel at both ears from the MacBook

Status: simulated, and tried on hardware with [one easy tone](../experiments/2026-12-24_20-05_first_cancelling_run.md),
not yet with a noise in the room. Figures are from
[the ear simulation](../experiments/2026-12-23_05-05_simulated_ears.md) unless said, not from hardware.

## Can one speaker cancel at both ears?

Partly. One signal has one level and one phase to choose, and two ears to satisfy. That works
when both ears hear nearly the same wave:

- **at low frequency**, where the head is small next to the wave
- **when the noise is straight ahead or behind**, so that it reaches both ears alike

In simulated rooms, one signal aimed at both ears gives about 10 dB from 100 to 200 Hz, 7 dB at
300 Hz and 3 dB at 500 Hz. That is a limit from physics, so a better controller cannot beat it.

## Two signals

The MacBook has a left and a right speaker. Driven separately they can satisfy both ears: about
20 dB at 150 to 200 Hz and 14 dB at 500 Hz, with the head position known to 2 cm.

They cost output, because close together they partly work against each other. At 100 Hz and
below the speakers run out first, and two signals then do little better than one.

`play/players.py` can drive them apart. The tone canceller plays the same on both;
`scripts/run_ears.py` drives them apart.

## The problem that comes first

The canceller makes the *phone* quiet. In the simulation, that leaves the ears about as loud as
before: 0 to 3 dB better up to 150 Hz, and louder in more than half the cases from 200 Hz up.
Neither one signal nor two can be aimed at the ears until the app can work out what the ears
hear from what a fixed microphone hears.

## What works: measure the noise at the ears once

[Simulated](../experiments/2026-12-23_05-13_simulated_ear_estimates.md) at 200 Hz, phone on the desk, two signals:

| How the ears are estimated | Reduction at both ears |
| --- | --- |
| Not at all, silence the phone (today) | -1 dB |
| From positions alone | 0 dB |
| Learned from 30 other noises in the room | 1 dB, or 2 dB with the Mac's microphone too |
| **Measured once with this noise, phone held at each ear** | **17 dB** |

This suits a steady noise that stays put, such as a fan. It must be repeated if the noise moves.
Without any [ear tracking](ear-tracking.md), it still gives about 13 dB after the head has moved
5 cm, and about 10 dB after 10 cm.

[Simulating the calibration itself](../experiments/2026-12-23_05-30_simulated_calibration.md),
one step after another, gives 15 dB at 200 Hz, and 12 dB for a whole 100 Hz hum with harmonics. The phone is needed only for the
calibration: the
MacBook's own microphone follows the noise afterwards ([ADR 0007](../adrs/0007-aim-with-the-mac-microphone.md)).

It needs **one source that stays put**. In the simulation, moving it 50 cm leaves nothing from
200 Hz up, and a second fan of a slightly different pitch, a tenth as strong, already costs 3 to 6 dB.

## Open questions

1. Can the phone measure the noise and both speakers at each ear, one after the other, to within
   about 5%? At 20% the gain halves. `--mode reuse` has been much further off than that.
2. How loud can each MacBook speaker play below 100 Hz? The simulator guesses.
3. Does the left and right separation in the simulation hold on a real MacBook on a real desk?

## Steps

| Step | Needs hardware | Done when |
| --- | --- | --- |
| 1. Simulate the ears for each way of aiming | no | done |
| 2. Simulate working out the ears' sound from fixed microphones | no | done: measuring this noise at the ears passes 10 dB at 200 Hz |
| 3. The measuring steps and a controller for two speakers and two ears, in the simulator | no | done: 15 dB at 200 Hz against the simulated 17 dB |
| 4. Separate left and right output, MacBook microphone input, wired into a session | to confirm | done: [run on the Mac](../experiments/2026-12-24_20-05_first_cancelling_run.md) |
| 5. Phone held at each ear in turn, anti-noise on and off | yes | reduction measured at both ears, so far for a tone the Mac played itself |

Step 5 with today's canceller is also the quickest check on this whole page. Run it with
[the guided first test](../first-test.md), which saves the sound and readings.
