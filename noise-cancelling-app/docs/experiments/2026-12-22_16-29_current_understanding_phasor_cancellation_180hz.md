# Current Understanding: phasor cancellation of a single tone

## Snapshot
- Status: `active`
- Last updated: `2026-12-22 16:29 UTC`
- Scope: 180 Hz, Pixel 10, "Huset JBL Flip 6" source, MacBook speaker anti-tone

## What We Know
- The tone generator bug (phase restarted every audio block) is fixed. Phone measurements from before 2026-12-21 are invalid.
- The two speakers differ by about 0.001 Hz on the phone clock.
- `run_phone_solve.py` reduced the tone by a median 37 to 44 dB (telemetry, three runs). One raw-audio check showed 35 to 37 dB median.
- The solved anti amplitude is about 0.0093 against a source amplitude of 0.04.

## What Seems Non-Viable
- Using pre-fix search results (preferred phases, geometry limits) to guide anything.

## What Still Looks Plausible
- The same method at other low frequencies and over longer holds (untested).
- A usefully large quiet area at low frequencies (untested).

## Current Constraint
The result holds at one microphone position, one tone, with nothing moving. A person's ear is not at the phone.

## Algorithm Overview
Measure the source to fit its drift, play one probe to get the anti speaker's path, solve for the anti-tone, then track (`src/phasor_control.py`).

## Domain Terms
- Source: the speaker playing the unwanted tone.
- Anti-tone: the cancelling wave from the Mac.
- Shared clock: the phone's running sample count, which makes phases in different windows comparable.

## Most Useful Next Experiments
1. Spatial extent: hold the anti-tone, move the phone 5, 10 and 20 cm.
2. Hold for several minutes and repeat the raw-audio check on each run.
3. Other frequencies.

## What To Change
- `verify_phone_solve.py` could pause for a phone move between recordings.

## What Not To Spend Time On
- Amplitude/phase grid searches; the solver reaches the answer directly.

## Evidence Links
- [2026-12-22_16-05_speaker_clock_check_180hz.md](2026-12-22_16-05_speaker_clock_check_180hz.md)
- [2026-12-22_16-13_first_phasor_solver_runs_180hz.md](2026-12-22_16-13_first_phasor_solver_runs_180hz.md)
- [2026-12-22_15-50_tone_generator_block_phase_fix.md](2026-12-22_15-50_tone_generator_block_phase_fix.md)

## Notes
Older understanding notes about the mic mode explorer are unaffected by this summary.
