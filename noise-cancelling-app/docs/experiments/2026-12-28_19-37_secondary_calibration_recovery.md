# Experiment: recover the local secondary calibration safely

## Status

`planned`. Written 2026-12-28 19:37 UTC before any sound.

## Known failure

The 19:34 93 Hz pilot at 0.001 FS measured 0.000045832 FS at the Mac microphone.
The runner rejected it because the measured pilot was not more than three times the quiet-floor
93 Hz component. The implied target amplitude was below the 0.005 FS cap, so the failure was
signal confidence, not digital headroom.

## Offline change

Use longer six-second quiet and pilot reads. Estimate the sine magnitude in each capture separately,
then retain the quiet magnitude as the floor. Captures restart their sample phase, so do not subtract
their complex phasors. If the 0.001 FS pilot fails the three-times-floor gate, retry once at 0.002 FS.
Do not retry again. Repeat the selected amplitude against a fresh quiet read. Keep the 0.005 FS cap,
0.000175 FS target, and three-times-floor confidence gate.

## Validation

Mock the prior 0.000045832 FS pilot with a 0.000025 FS floor, then verify the single 0.002 FS retry
accepts a 0.000091664 FS result. Mock an ambiguous retry and verify it still rejects, retaining the
floor and both pilot results in the failure artifact. Run Ruff and complexipy.

No hardware run is authorized by this note. A later live attempt needs fresh preflight, matching volume,
the existing growth guard, and full rollback.
