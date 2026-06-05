# Experiment: 180 Hz source visibility sweep

## Status
- `completed`
- Start time: 2026-06-05:08-37-10
- End time: 2026-06-05:08-37-20

## Purpose
Check whether the JBL source path is still visible to the phone mic at `180 Hz` before retrying the quiet-spot hold.

## Hypothesis
If the JBL path is healthy, the phone should see a visible tone at one or more source amplitudes, starting at the quiet defaults.

## Control
Ambient mic reading with the JBL source amplitude at `0.0`.

## Variable
Sweep source amplitudes `0.04, 0.06, 0.08, 0.10, 0.12` at `180 Hz`.

## Primary Metric
Phone-mic visibility of the `180 Hz` source tone relative to ambient.

## Stop Condition
Stop once the full amplitude sweep shows whether the source path is visible at any of the tested amplitudes.

## Setup
- Device(s): JBL Flip 5 source, phone mic as measurement point
- Signal type: `180 Hz` tone
- Control path: `scripts/run_phone_source_visibility.py`
- Important parameters: `--source-output-device "JBL Flip 5" --source-frequency-hz 180 --source-amplitudes 0.04,0.06,0.08,0.10,0.12 --warmup-sec 3 --measure-sec 2`
- Prep: latest deterministic phone/Mac setup and fresh phone reload

## Setup Command
`./.venv/bin/python scripts/reload_phone_testbed.py`

## Run Command
`./.venv/bin/python scripts/run_phone_source_visibility.py --source-output-device "JBL Flip 5" --source-frequency-hz 180 --source-amplitudes 0.04,0.06,0.08,0.10,0.12 --warmup-sec 3 --measure-sec 2 --poll-sec 0.25 --output-dir runs/phone_source_visibility`

## Procedure
1. Reload the phone testbed with a clean Metro cache.
2. Verify the phone heartbeat and mic meter are ready.
3. Run the short source-visibility sweep.
4. Check whether any amplitude clears the visibility gate.

## Expected Failure Mode
The JBL path remains invisible at every tested amplitude, which means the quiet-spot hold cannot be trusted until the source path is restored.

## Artifacts
- `runs/phone_source_visibility/20260605-083710_phone_source_visibility/report.json`
- `runs/phone_source_visibility/20260605-083710_phone_source_visibility/phone_mic_samples.jsonl`

## Results
- Ambient stayed at `-120 dBFS`.
- Every tested source amplitude from `0.04` through `0.12` stayed at `-120 dBFS`.
- `visible_amplitudes` was empty.

## Decision
- `repeat`

## Conclusion
The JBL source path is not visible in this sweep at any tested amplitude, so the current quiet-spot failures are not just a tracker issue.

## Next Step
Check the physical JBL source path and placement, then rerun the source-visibility sweep before any more quiet-spot validation.
