# Current Goal Snapshot

## Previous Goal
Determine whether the current `180 Hz` setup can sustain about `5 dB` of phone-measured reduction for a prolonged hold using the existing JBL/Mac/phone geometry and the bounded harness.

## Previous Goal Status
`completed`

## Active Goal
Implement tracking logic for the `180 Hz` hold so the null can be re-centered during a longer window instead of collapsing back to control.

## Why
The prolonged hold test showed the short `180 Hz` null did not persist: the 30-second final hold collapsed to roughly control-like behavior, with only `0.1903 dB` RMS reduction and `-0.0394 dB` tone reduction by the end.

## Next Check
Build a bounded tracking pass for the `180 Hz` hold and verify whether it can preserve roughly `5 dB` across a longer window without turning the experiment back into a broad sweep.
