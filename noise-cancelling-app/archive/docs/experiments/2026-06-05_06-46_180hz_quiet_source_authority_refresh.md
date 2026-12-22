# Experiment: 180 Hz quiet-source authority refresh

## Status
- `done`
- Start time: 2026-06-05:06-46-00
- End time: 2026-06-05:06-47-20

Approximate time spent on different stages in the experiment:

- prep and note setup: 0 min

## Purpose
Check whether lowering the JBL source to the quietest still-visible 180 Hz level improves the Mac anti-noise authority enough to support a more stable quiet-spot hold.

## Hypothesis
If the source is lowered from `0.06` to `0.04` while staying visible at the phone mic, then the anti-tone should become more competitive relative to the source and the authority estimate should improve, because the source is no longer dominating the geometry as much.

## Control
The previous `180 Hz` quiet-source default of `0.06` in the same JBL/Mac/phone geometry.

## Variable
Lower the source amplitude to `0.04` while keeping the rest of the geometry and measurement path unchanged.

## Primary Metric
Whether the authority calibration reports usable source visibility and anti-to-source authority at `180 Hz`.

## Stop Condition
Stop when the lower source level either produces a visibly better authority relationship than `0.06`, or proves too weak to be useful for the next validation step.

## Setup
- Device(s): JBL Flip 5 source, MacBook Pro Speakers anti-noise, phone mic as measurement point
- Signal type: `180 Hz` tone
- Control path: `scripts/run_phone_source_authority.py`
- Important parameters: `--frequencies-hz 180`, `--source-amplitude 0.04`, `--anti-amplitudes 0.03,0.06,0.09,0.12,0.18`
- Source settings: JBL Flip 5, generated source level `0.04`
- Anti-noise settings: MacBook Pro Speakers, Mac system volume `100`, anti amplitudes swept while the source stays at `0.04`
- Commit hash: current branch state before the calibration run
- Hardware check: the prepared phone/Mac testbed is expected to remain available; rerun deterministic prep before the calibration if state drifted

## Setup Command
`./.venv/bin/python scripts/prepare_phone_testbed.py`

## Run Command
`./.venv/bin/python scripts/run_phone_source_authority.py --server-url http://127.0.0.1:8765 --source-output-device "JBL Flip 5" --anti-output-device "MacBook Pro Speakers" --frequencies-hz 180 --source-amplitude 0.04 --anti-amplitudes 0.03,0.06,0.09,0.12,0.18 --output-dir runs/phone_source_authority`

## Procedure
1. Inspect the target UI/device state.
2. Create or update this note.
3. Verify the actual hardware in use, and do not assume a device chain from memory or prior runs.
4. Run the smallest meaningful test.
5. Repeat only if the result is surprising or borderline.

## Expected Failure Mode
The quieter source is still visible but the anti-tone remains too weak, or the source becomes too weak to use as a stable controller input.

## Artifacts
- `runs/phone_source_authority/.../report.json`
- `runs/phone_source_authority/.../phone_mic_samples.jsonl`

## Results
- The quieter `0.04` source level stayed visible enough for authority estimation.
- The best anti-noise amplitude in this sweep was `0.18`.
- The anti-to-source gap stayed large enough to be usable: `anti_vs_source_db = 45.136900635909655`.
- The source tone magnitude at the phone was `-77.32780409950445 dBFS`.

## Decision
- `promote`

## Conclusion
The quieter `0.04` source level is a valid operating point for authority work, so it is worth carrying into the next live validation. It does not by itself prove the controller can hold the null, but it is quiet enough to keep experimenting with.

## Next Step
Use the quieter `0.04` source level in a live `180 Hz` quiet-spot validation and compare the hold against the older `0.06` runs.

## Notes
- The source visibility sweep showed `0.04` is still visible, so this is a reasonable next test.
- If the authority relationship improves, it may be worth refreshing the final validation at the lower source level.
