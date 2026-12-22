# Experiment: 180 Hz source visibility sweep

## Status
- `done`
- Start time: 2026-06-05:06-44-00
- End time: 2026-06-05:06-45-40

Approximate time spent on different stages in the experiment:

- prep and note setup: 0 min

## Purpose
Check whether a slightly quieter `180 Hz` source level still stays visible enough at the phone mic to justify lowering the source amplitude before the next authority or tracker iteration.

## Hypothesis
If the phone still sees the `180 Hz` source clearly at a slightly quieter source amplitude, then we can lower the source level without losing the ability to diagnose or tune the anti-tone, which should make the anti-noise less faint and reduce authority imbalance.

## Control
The current quiet default source level of `0.06` for the JBL Flip 5 in the same JBL/Mac/phone geometry.

## Variable
A small sweep of quieter `180 Hz` source amplitudes.

## Primary Metric
Whether the phone sees the `180 Hz` source strongly enough to stay above the visibility gate.

## Stop Condition
Stop when the sweep identifies the quietest source amplitude that is still clearly visible, or shows that lowering the source amplitude any further makes the source unusable.

## Setup
- Device(s): JBL Flip 5 source, MacBook Pro Speakers anti-noise path kept idle, phone mic as measurement point
- Signal type: `180 Hz` source tone
- Control path: `scripts/run_phone_source_visibility.py`
- Important parameters: `--source-frequency-hz 180`, `--source-amplitudes 0.04,0.05,0.06,0.08`
- Source settings: JBL Flip 5, source amplitude sweep
- Anti-noise settings: MacBook Pro Speakers are not used in this sweep; Mac volume remains at `100` from the standard prep
- Commit hash: current branch state before sweep
- Hardware check: the prepared phone/Mac testbed should be reused if still healthy; rerun deterministic prep first if it drifted

## Setup Command
`./.venv/bin/python scripts/prepare_phone_testbed.py`

## Run Command
`./.venv/bin/python scripts/run_phone_source_visibility.py --server-url http://127.0.0.1:8765 --source-output-device "JBL Flip 5" --source-frequency-hz 180 --source-amplitudes 0.04,0.05,0.06,0.08 --warmup-sec 8 --measure-sec 3 --poll-sec 0.25 --output-dir runs/phone_source_visibility`

## Procedure
1. Inspect the target UI/device state.
2. Create or update this note.
3. Verify the actual hardware in use, and do not assume a device chain from memory or prior runs.
4. Run the smallest meaningful test.
5. Repeat only if the result is surprising or borderline.

## Expected Failure Mode
The lower source amplitudes stop being clearly visible at the phone mic, which would mean we cannot lower the source much further without losing diagnostic reliability.

## Artifacts
- `runs/phone_source_visibility/.../report.json`
- `runs/phone_source_visibility/.../phone_mic_samples.jsonl`

## Results
- `0.04`, `0.05`, `0.06`, and `0.08` were all visible at the phone mic.
- The quietest still-visible source amplitude in this sweep was `0.04`.
- This means the source can be lowered from the older `0.06` default without losing basic visibility.

## Decision
- `promote`

## Conclusion
The source can be lowered to `0.04` and still remain visible, so the quieter source level is a valid diagnostic floor for the next authority and validation runs.

## Next Step
Use `0.04` for the authority refresh and the follow-up live validation, then see whether the lower source level improves the hold.

## Notes
- The user reported the anti-tone was faint; if the source can be lowered without breaking visibility, that may improve the balance.
- Keep the sweep narrow. The point is to test the floor, not to reopen a broad search.
