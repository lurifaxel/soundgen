# Current Understanding: 140 Hz proof, broader scope open

## Snapshot
- Status: `done`
- Last updated: `2026-05-27 18:24 UTC`
- Scope: What the experiment program now says about the JBL Flip 5, MacBook speaker, Android phone, and current placement after the `140 Hz` proof run.

## What We Know
- The `140 Hz` quiet-spot target is proven on the current setup.
- The adaptive harness can find a candidate, confirm it over repeated windows, and hold it for `10 s`.
- The winning `140 Hz` candidate was amplitude `0.105`, phase `22.5 deg`.
- The final 10-second hold measured `7.43 dB` reduction versus the local source-only control.
- The phone mic feedback path is usable and the phone low-frequency estimate can lock onto `140 Hz` with high confidence when the source is healthy.

## What Seems Non-Viable
- `80 Hz` on the same geometry is still not viable from the earlier authority and visibility work.
- The earlier broader `80/140/200 Hz` target is not proven as a whole, because only `140 Hz` has been completed successfully.

## What Still Looks Plausible
- Repeating the exact `140 Hz` setup should be feasible for repeatability confidence.
- `200 Hz` is still plausible in principle because the authority check looked favorable there, but it has not been proven.
- Placement changes could still make `80 Hz` viable, but that is a separate setup question.

## Current Constraint
- The narrow `140 Hz` objective is no longer blocked.
- The remaining unknown is whether the `140 Hz` result repeats cleanly and whether any broader multi-tone target is worth resuming.

## Algorithm Overview
- The current 140 Hz result came from an adaptive quiet-spot search.
- The runner started the JBL source at `140 Hz`, used the phone mic heartbeat to estimate the source band after warmup, scored candidate MacBook anti-tones against a nearby source-only control, then repeated the top candidates before a 10-second final hold.
- The winning candidate was selected from the repeated confirmation windows, not from a single short probe.
- The harness kept local controls and the final hold separate so short-lived transients would not count as success.

## Domain Terms
- `JBL Flip 5`: the Bluetooth speaker used as the external noise source.
- `MacBook speaker`: the anti-noise speaker that plays the cancelling tone.
- `Android phone mic`: the feedback sensor that measures whether the sound got quieter.
- `dBFS`: a digital level measure from the phone mic pipeline, not calibrated room loudness.
- `Source-only control`: a measurement of the JBL tone without anti-noise so the candidate can be compared against a nearby baseline.
- `Quiet spot`: the anti-tone setting that makes the phone mic read lower than the source-only control.
- `Hold`: the final 10-second validation window that must stay quiet enough to count.
- `Candidate confirmation`: repeating the strongest short-window candidates before trusting them.

## Most Useful Next Experiments
- Rerun the same `140 Hz` setup to check repeatability.
- If repeatable, decide whether the project stays scoped to `140 Hz` or expands back to `200 Hz`.

## What To Change
- Keep the current harness.
- Record JBL source level in future notes whenever source amplitude changes.

## What Not To Spend Time On
- More optimization on `80 Hz` with the current geometry.
- More source-visibility debugging for `140 Hz` unless the signal path regresses.

## Evidence Links
- [140 Hz quiet spot proof](/Users/axel/Dev/soundgen/noise-cancelling-app/docs/experiments/2026-05-27_16-25_140hz_quiet_spot_proof.md)
- [Phone source authority max volume](/Users/axel/Dev/soundgen/noise-cancelling-app/docs/experiments/2026-05-27_11-06_phone_source_authority_max_volume.md)
- [JBL source visibility sweep](/Users/axel/Dev/soundgen/noise-cancelling-app/docs/experiments/2026-05-27_12-56_jbl_source_visibility_sweep.md)

## Notes
- This snapshot supersedes the earlier broader viability summary for day-to-day decision making.
- The earlier broad summary remains useful historically, but this file is the freshest state of the project.
