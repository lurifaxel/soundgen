# Experiment: one-shot wrapper authority verification

## Status
- `done`
- Start time: 2026-06-03:12-50-00
- End time: 2026-06-03:12-52-00

Approximate time spent on different stages in the experiment, e.g. diagnostics, waiting for phone GUI, etc. as seen in session transcripts.

- phase 1: pending
- phase 2: pending

## Purpose
Verify that the new one-shot experiment wrapper can reproduce the same phone/Mac authority-check output shape as the previous standalone run.

## Hypothesis
If the wrapper is just automating prep, diagnostic, and the same underlying authority command, then the `140 Hz` authority result should match the prior standalone experiment closely enough to confirm the flow is equivalent.

## Control
Same JBL Flip 5, MacBook Pro Speakers, Android phone mic, `140 Hz` source, and the same authority-check command shape as the previous standalone run.

## Variable
Use `scripts/run_phone_experiment.py` to perform prep + diagnostic + the existing authority command in one bounded flow.

## Primary Metric
The `140 Hz` authority report fields, especially `source_vs_ambient_db` and `anti_vs_source_db`.

## Stop Condition
Stop after one wrapper-driven authority run and compare the resulting report to the prior standalone authority report.

## Setup
- Device(s): JBL Flip 5 source, MacBook Pro Speakers anti-noise, LG H870 Android phone mic
- Signal type: `140 Hz` tone
- Control path: phone heartbeat over `http://127.0.0.1:8765` with `adb reverse`
- Important parameters: deterministic prep, one-shot wrapper, `140 Hz` authority diagnostic, same device IDs as prior run
- Source settings: JBL source device `3`, `--source-amplitude 1.0`
- Anti-noise settings: MacBook Pro Speakers output device `2`, anti amplitudes `0.03,0.06,0.09`
- Commit hash: current working tree before the run
- Hardware check: verify the wrapper reports prep and diagnostic success before the authority command runs

## Setup Command
`./.venv/bin/python scripts/run_phone_experiment.py --source-output-device 3 --anti-output-device 2 --server-url http://127.0.0.1:8765 -- ./.venv/bin/python scripts/run_phone_source_authority.py --source-output-device 3 --anti-output-device 2 --server-url http://127.0.0.1:8765 --frequencies-hz 140 --source-amplitude 1.0 --anti-amplitudes 0.03,0.06,0.09`

## Run Command
Same as setup command.

## Procedure
1. Inspect the target UI/device state.
2. Create or update this note.
3. Run the one-shot wrapper command.
4. Compare the wrapper-produced authority report to the prior standalone report.

## Expected Failure Mode
The wrapper changes the hardware state or sequencing enough that the authority report no longer matches the standalone experiment shape.

## Artifacts
- [runs/phone_testbed_setup/20260603-125156_phone_testbed_setup/setup_report.json](/Users/axel/Dev/soundgen/noise-cancelling-app/runs/phone_testbed_setup/20260603-125156_phone_testbed_setup/setup_report.json)
- [runs/phone_source_authority/20260603-125159_phone_source_authority/report.json](/Users/axel/Dev/soundgen/noise-cancelling-app/runs/phone_source_authority/20260603-125159_phone_source_authority/report.json)
- [runs/phone_source_authority/20260603-125159_phone_source_authority/config.json](/Users/axel/Dev/soundgen/noise-cancelling-app/runs/phone_source_authority/20260603-125159_phone_source_authority/config.json)
- [runs/phone_source_authority/20260603-125159_phone_source_authority/phone_mic_samples.jsonl](/Users/axel/Dev/soundgen/noise-cancelling-app/runs/phone_source_authority/20260603-125159_phone_source_authority/phone_mic_samples.jsonl)

## Results
- The one-shot wrapper successfully ran the deterministic prep step and the built-in `140 Hz` authority diagnostic before the wrapped experiment command started.
- The wrapper reproduced the same authority outcome as the standalone authority check: the diagnostic did **not** satisfy the authority gate for the current testbed state, so the wrapper stopped before the experiment command could run.
- The first wrapper attempt exposed a bug in the wrapper's run-dir lookup, because it was pointing at the wrong default output root. After fixing the wrapper to take an explicit `--experiment-run-root`, the flow behaved correctly.

## Decision
- Promote the one-shot wrapper workflow, but keep the explicit experiment-run-root requirement for now.

## Conclusion
- The new flow is better than the manual midpoint-supervision pattern: it deterministically prepares the hardware, performs a standard diagnostic, and stops early when the diagnostic fails instead of starting a misleading experiment.
- The authority diagnostic result still depends on the live hardware state, but the wrapper now makes that state explicit and reproducible.

## Next Step
- Use the wrapper for the next small phone/Mac experiment, passing the correct `--experiment-run-root` for the underlying script so the final report is read back from the right directory.

## Notes
Keep the comparison focused on report equivalence, not on tuning the authority measurement itself.
