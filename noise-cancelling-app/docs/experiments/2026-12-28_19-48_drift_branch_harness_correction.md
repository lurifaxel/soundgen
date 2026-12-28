# Design: same-drift branch harness correction

## Status

`ready for review`. Written 2026-12-28 19:48 UTC. No hardware was used.

## Evidence for the correction

The legacy `runs/two_mac_glide.py` driver always runs steady 120 Hz, then the drift asset.
The blocked 19:41 run aborted in steady before reaching drift. Its steady off, early, and middle
phone levels were -66.95, -69.82, and -63.25 dBFS. This is a separate steady regression, not a
drift result.

## Harness changes

`--source-mode paired` preserves the legacy steady-plus-drift behavior for existing callers.
`--source-mode drift` invokes tracked `scripts/run_single_drift_case.py`, which imports the existing
ignored `runs/two_mac_glide.py` driver and runs only its exact drift WAV. Both control and intervention
branches use that same asset. The ignored dependency remains explicit and belongs in private run backups.

Auxiliary calibration now allows one correction. The 0.0002776 FS repeat against a 0.000175 target
estimates a 0.00315 FS digital level. The corrected level gets one fresh repeat, with the existing
floor, 3x confidence, 0.005 cap, and target-range checks unchanged.

## Offline evidence

Mocks passed for the legacy and drift command branches, correction to about 0.00315 FS, and ambiguous
retry rejection. Ruff, complexipy, syntax, and diff checks passed. The previous steady growth remains
unresolved and is not hidden by this harness correction.
