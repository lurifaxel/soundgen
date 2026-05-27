# Current Understanding: 140 Hz quiet-spot proof

## Snapshot
- Status: `done`
- Last updated: `2026-05-27 16:37 UTC`
- Scope: The current JBL Flip 5, MacBook speaker, Android phone, and placement for the single-tone `140 Hz` quiet-spot target.

## What We Know
- The `140 Hz` quiet-spot target is now proven on the current setup.
- The phone mic feedback path is usable and the phone low-frequency estimate can lock onto `140 Hz` with high confidence when the source is healthy.
- The adaptive harness can find a candidate, confirm it over repeated windows, and hold it for `10 s`.
- The winning candidate was `140 Hz`, amplitude `0.105`, phase `22.5 deg`.
- The final 10-second hold measured `7.43 dB` reduction versus the local source-only control.

## What Seems Non-Viable
- `80 Hz` on the exact same geometry is still not viable from the earlier authority and visibility work.
- The exact current setup was not good enough for the broader `80/140/200 Hz` goal, but that broader scope is no longer the active target.

## What Still Looks Plausible
- Repeating `140 Hz` for reproducibility should still be feasible.
- A future `200 Hz` run may also be plausible because the MacBook authority check was favorable there, but it has not been proven.
- Placement changes could open up `80 Hz`, but that remains a separate question.

## Current Constraint
- The work is no longer blocked for the `140 Hz` target.
- The remaining limitation is reproducibility and whether the result generalizes beyond this one confirmed setup.

## Most Useful Next Experiments
- Rerun the same `140 Hz` setup to check repeatability.
- If repeatable, decide whether to stop at the single-tone proof or continue with `200 Hz`.

## What To Change
- Keep the current harness and repeat the same `140 Hz` candidate search if you want confidence.
- Record JBL source level in future notes whenever source amplitude changes.

## What Not To Spend Time On
- More optimization on `80 Hz` with the current geometry.
- More source-visibility debugging for the `140 Hz` target unless the signal path regresses.

## Evidence Links
- [140 Hz quiet spot proof](/Users/axel/Dev/soundgen/noise-cancelling-app/docs/experiments/2026-05-27_16-25_140hz_quiet_spot_proof.md)
- [Phone source authority max volume](/Users/axel/Dev/soundgen/noise-cancelling-app/docs/experiments/2026-05-27_11-06_phone_source_authority_max_volume.md)
- [JBL source visibility sweep](/Users/axel/Dev/soundgen/noise-cancelling-app/docs/experiments/2026-05-27_12-56_jbl_source_visibility_sweep.md)

## Notes
- This snapshot reflects the narrowed `140 Hz` objective, not the earlier broader `80/140/200 Hz` scope.
- The earlier broad snapshot is still useful historically, but this file is the current state of play.
