# Experiment: the first real try of the phone by the noise, and the fixes

## Status
- `done`: axel's run on the Mac, 2026-12-27 about 15:58 UTC; fixes tried in simulation only. Written afterwards.

## Result on the Mac
`python scripts/phone_by_noise.py`, hum on the other Mac, run `20261227-155810-446258`. axel: "It did not work at all,
couldn't tell the difference of on or off at all. Some slight crackling on the main mac as well."

## What the logs show
- Every space "on" set the phone follower up again (about 10 s), so it followed for only about 3, 4 and 6 s.
- The sound sent jumped in phase by up to 170 degrees: (a) the fade between two commands played the old one at
  the new pitch, which some minutes into the sound is another phase altogether; (b) a new pitch and its balance
  could land in different audio blocks. Both were in all following at the ears, not only the phone's.
- Clocks: in silence the phone's pitches were within 0.02 rad/s of the Mac's; about -15 parts in a million.
- The phone heard the anti-tones about as loud as the noise at 102 and 153 Hz, and a fifth to a quarter at 120
  and 240 Hz (rough: the noise itself moved). The Mac heard them 1.2, 1.5, 2 and 5 times the noise. The note's
  1/30 was far too hopeful; the leak at 102 Hz alone made the clock estimate and the following useless.
- The ear fit was poor (50 to 110% unexplained), as in the four runs earlier that day: not from the one held
  position.

## Fixes
- Space only silences; set up once; "QUIET NOW" when it is.
- A tone whose anti-tone the Mac hears at most twice the noise is followed from the Mac, the rest from the phone.
  The leak is measured three times.
- Fades keep the phase across a new pitch; a change to several tones is played at once; every change is stepped.
- The clock starts at -15 parts in a million and is measured whenever the anti-tones are off for a few seconds.
  Reading it from the tones while playing was tried and was too poor (-37 and -3 where -15 was true).
- A phone that does not answer is said within 3 s.

## Simulated afterwards
Desk set like the run (Mac ρ 1 to 5, phone leak as above), dB(A) quieter at the ears: today 1.9, continuous 2.5,
phone 2.9; with 1 s of Wi-Fi delay 1.2; with the phone hearing 0.3 of the Mac's leak 0.5. With the Mac hearing its
anti-tones up to 13 times the noise, as in earlier runs: today and continuous 0.2, phone 2.9 if it hears them
little, else nothing (the runaway guard stops it). Clock 75 parts in a million off and never silenced: nothing.
`tests/rehearsal.py` runs axel's keys with space pressed again and again.

## Limits
The desk's figures for what the phone hears come from one short run. No real run of the fixed code yet.

## Decision
`keep` as a switch.

## Next Step
axel: the same command; leave it quieting for a minute, switching off for 5 s now and then.
