# Current Understanding: cancelling steady tonal noise

## Snapshot
- Status: `active`
- Last updated: `2026-12-22 19:28 UTC`
- Scope: Pixel 10 microphone, "Huset JBL Flip 6" noise, MacBook speaker anti-noise, nothing moved

## What We Know
- Single tones from 80 to 500 Hz drop 17 to 47 dB in raw audio.
- Four unknown tones at once: 25 to 26 dB over 50 to 2000 Hz.
- A hum with four harmonics and hiss: 25 to 28 dB at a moderate level, held for ten minutes; 12 to 14 dB at about twice that level, limited by MacBook bass at 100 Hz.
- A level and time change in the noise is corrected in about 10 s without recalibrating (two runs with the final settings). New tones can be added while running.
- Intermittent room noise is left alone.

## What Seems Non-Viable
- Cancelling quiet, unsteady room noise with this seconds-slow loop.
- Cancelling hiss or sudden sounds: they need reaction in milliseconds.
- Demanding more bass from the MacBook speakers.

## What Still Looks Plausible
- A useful quiet area at low frequencies (untested).
- A louder or bass-capable anti speaker for louder noise (untested).
- A real appliance hum or fan instead of a played recording (untested).

## Current Constraint
Every result is at one microphone position. Whether a person's ears would notice is unknown.

## Algorithm Overview
Record 8 s, detect tones, measure each tone's level and phase on the phone's sample clock, probe all at once, solve each anti-tone, then keep correcting. See `src/phasor_control.py`, `src/multi_tone.py`, ADR 0003.

## Domain Terms
- Anti-tone: the cancelling wave from the Mac.
- Tone bank: the phone's level and phase readings for every tone, from one window.
- Hum: a low tone with its harmonics, as from mains equipment or a fan.

## Most Useful Next Experiments
1. Spatial extent: hold the anti-noise, move the phone 5, 10 and 20 cm.
2. A real fan or appliance as the noise source.
3. Use both MacBook speaker channels, or a second mic position, for a larger quiet area.

## What To Change
- Measure the speakers' actual output limit per frequency and keep tones within it.

## What Not To Spend Time On
- Amplitude and phase grid searches.

## Evidence Links
- [2026-12-22_18-21_single_tone_frequency_sweep.md](2026-12-22_18-21_single_tone_frequency_sweep.md)
- [2026-12-22_18-33_cancel_unknown_tones.md](2026-12-22_18-33_cancel_unknown_tones.md)

## Notes
JBL physical volume was not recorded, so absolute levels are only comparable within this setup.
