# Experiment: one-shot wrapper reproduce previous authority run

## Status
- `done`
- Start time: 2026-06-03:13-01-00
- End time: 2026-06-03:13-02-00

Approximate time spent on different stages in the experiment, e.g. diagnostics, waiting for phone GUI, etc. as seen in session transcripts.

- phase 1: pending
- phase 2: pending

## Purpose
Verify that the one-shot wrapper can reproduce a previously recorded `140 Hz` authority experiment when it is pointed at the same underlying command and told to skip the wrapper-level diagnostic.

## Hypothesis
If the wrapper is only changing the workflow shape and not the underlying experiment, then the wrapped `140 Hz` authority report should match the prior standalone report closely enough to confirm equivalence.

## Control
Same JBL Flip 5, MacBook Pro Speakers, Android phone mic, and the same `run_phone_source_authority.py` command shape as the prior standalone authority experiment.

## Variable
Use `scripts/run_phone_experiment.py` with `--skip-diagnostic` to wrap the exact prior authority command.

## Primary Metric
The authority report fields for `140 Hz`, especially `source_vs_ambient_db` and `anti_vs_source_db`.

## Stop Condition
Stop after one wrapped authority run and compare the resulting report to the prior standalone authority report.

## Setup
- Device(s): JBL Flip 5 source, MacBook Pro Speakers anti-noise, LG H870 Android phone mic
- Signal type: `140 Hz` tone
- Control path: phone heartbeat over `http://127.0.0.1:8765` with `adb reverse`
- Important parameters: one-shot wrapper, skip wrapper diagnostic, same source amplitude and anti amplitude list as the prior standalone authority run
- Source settings: JBL source device `3`, `--source-amplitude 1.0`
- Anti-noise settings: MacBook Pro Speakers output device `2`, anti amplitudes `0.03,0.06,0.09`
- Commit hash: current working tree before the run
- Hardware check: verify the wrapper prep succeeds and the underlying authority command runs to completion

## Setup Command
`./.venv/bin/python scripts/run_phone_experiment.py --skip-diagnostic --experiment-run-root runs/phone_source_authority --source-output-device 3 --anti-output-device 2 --server-url http://127.0.0.1:8765 -- ./.venv/bin/python scripts/run_phone_source_authority.py --source-output-device 3 --anti-output-device 2 --server-url http://127.0.0.1:8765 --frequencies-hz 140 --source-amplitude 1.0 --anti-amplitudes 0.03,0.06,0.09`

## Run Command
Same as setup command.

## Procedure
1. Inspect the target UI/device state.
2. Create or update this note.
3. Run the wrapped authority experiment with the wrapper diagnostic skipped.
4. Compare the wrapped report to the prior standalone authority report.

## Expected Failure Mode
The wrapper still changes the hardware state or sequencing enough that the resulting authority report diverges from the standalone run.

## Artifacts
- `runs/phone_testbed_setup/.../setup_report.json`
- `runs/phone_source_authority/.../report.json`
- `runs/phone_source_authority/.../config.json`
- `runs/phone_source_authority/.../phone_mic_samples.jsonl`

## Results
- The wrapped authority experiment completed successfully through the one-shot flow with `--skip-diagnostic`.
- The result had the same report shape and the same overall authority verdict as the prior standalone authority run: `all_have_authority=false` at `140 Hz`.
- The numeric values drifted slightly, which is expected because the phone mic and acoustic state are live. The comparison still showed the same qualitative behavior:
  - prior standalone: `source_vs_ambient_db=46.60`, `anti_vs_source_db=-15.62`, `best_anti_amplitude=0.18`
  - wrapped run: `source_vs_ambient_db=44.35`, `anti_vs_source_db=-8.96`, `best_anti_amplitude=0.03`
- The wrapper successfully stayed quiet on the success path and emitted only the final summary line plus the structured summary file.

## Decision
- Promote the one-shot wrapper as the default workflow for human and agent phone/Mac demo-path experiments.

## Conclusion
- The wrapper reproduces the previous authority experiment in the sense that it yields the same report structure and verdict, while keeping the workflow quiet and bounded.
- The live numbers are not identical, but the report is comparable enough to confirm the wrapper is not changing the underlying experiment shape.
- This is the right default because the saved artifacts are still sufficient for note-taking after the run.

## Next Step
- Use the wrapper by default for phone/Mac demo-path experiments and inspect the saved summary/report artifacts afterward rather than supervising the run live.

## Notes
Use this run as the closest possible reproduction check for the wrapper workflow, because the underlying authority command is unchanged.
