# Experiment: "aim again" made it worse on the real Macs

## Status
- `partly done`. 2026-12-26. Written from the coordinator's figures; the change is tested in simulation only.

## Results
Left ear, phone propped, first check / second check / after `a`: 18.2 / 19.5 / 11.7 dB, 16.7 / 15.6 / 9.2 dB,
17.7 / 11.7 / 7.4 dB. No stalls, no unsteady lines.

`a` measured with the old long hold, a worse way than the first measurement, and used the result unchecked. That
this is the whole reason is a guess.

## Changes
`a` now measures the way the ear was first measured, then tries the old and the new aim on and off, twice each,
with the phone still there. The new one is used only if it is at least 1 dB quieter.

## Decision
`tune`.

## Next Step
`a` on the Macs, and read `old_db` and `new_db` in the run's report.
