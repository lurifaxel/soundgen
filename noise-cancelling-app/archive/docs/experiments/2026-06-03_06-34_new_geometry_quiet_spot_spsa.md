# Experiment: new geometry quiet-spot SPSA

## Status
- `done`
- Start time: 2026-06-03:06-34-00
- End time: 2026-06-03:06-37-17

Approximate time spent on different stages in the experiment, e.g. diagnostics, waiting for phone GUI, etc. as seen in session transcripts.

- setup and note prep: 2 min
- quiet-spot run: 3 min
- review and writeup: 1 min

## Purpose
Check whether the calibration-seeded quiet-spot SPSA path can still find a useful `140 Hz` candidate when the JBL source is moved to the new 5 m geometry.

## Hypothesis
If the source is farther away and more realistic, then the calibration-seeded SPSA path will either find a weaker but still valid quiet spot or clearly fail the hold, because the source/anti balance at the phone mic changes with geometry.

## Control
The phone placement, MacBook anti-noise path, phone app/server path, and search settings stay the same. Only the JBL source geometry changes to the new 5 m placement.

## Variable
Source placement / distance in the room.

## Primary Metric
Best confirmed `140 Hz` reduction and final hold behavior from `scripts/run_phone_quiet_spot_search.py`.

## Stop Condition
Stop after one short validation run that is comparable to the earlier SPSA proof and clearly records whether the family still produces a useful short-lived candidate on the new geometry.

## Setup
- Device(s): JBL Flip 5 source, MacBook anti-noise, Android phone mic
- Signal type: `140 Hz` tone search
- Control path: phone app connected over `adb reverse` to `http://127.0.0.1:8765`
- Important parameters: current geometry, source amplitude, anti amplitude/phase seed, telemetry-guided ranking, calibration-seeded SPSA
- Source settings: JBL Flip 5 is about `5 m` away from the MacBook and phone, `--source-amplitude 0.16`
- Anti-noise settings: MacBook Pro Speakers output device `2`, anti amplitudes in the usual search range
- Commit hash: current working tree before this run
- Hardware check: confirm the phone heartbeat is live and the Mac system output is on the built-in speakers before starting the run

## Run Command
`./.venv/bin/python scripts/run_phone_quiet_spot_search.py --source-output-device 3 --anti-output-device 2 --server-url http://127.0.0.1:8765 --source-frequency-hz 140 --source-amplitude 0.16 --search-frequencies-hz 140 --search-mode spsa --secondary-path-ir runs/20260528-200942/secondary_path_ir.npy --secondary-path-report runs/20260528-200942/secondary_path_report.json --confirmation-candidates 3 --confirmation-repeats 2 --confirmation-score-sec 1.0 --final-hold-sec 2.0 --required-success-sec 2.0`

## Procedure
1. Inspect the target UI/device state.
2. Create or update this note.
3. Verify the actual hardware in use, and do not assume a device chain from memory or prior runs.
4. Run the smallest meaningful test.
5. Repeat only if the result is surprising or borderline.

## Expected Failure Mode
The SPSA path no longer produces a strong short-lived candidate, or the final hold remains too unstable for the new geometry.

## Artifacts
- `runs/phone_quiet_spot_search/.../config.json`
- `runs/phone_quiet_spot_search/.../phone_mic_samples.jsonl`
- `runs/phone_quiet_spot_search/.../report.json`

## Results
The run found a strong short-lived `140 Hz` pocket, but the 2-second hold did not stay above the gate.

Key numbers:
- Seed candidate: `140 Hz / 0.09 / 281.85°`
- Best evaluated candidate: `140 Hz / 0.07 / 251.85°`
- Best single evaluation: `17.09 dB` reduction vs local source-only control
- Confirmation mean: `17.54 dB`
- Final 2-second hold: `140 Hz / 0.064 / 251.85°`, but the summary gate reported `ok=false`
- Success gate: `10 dB for 2 s` in the current script

## Decision
- `tune`

## Conclusion
The new 5 m geometry still allows a strong short-lived cancellation pocket, so the setup is not dead. But the final hold and gate logic did not turn that pocket into a durable pass, which means the remaining problem is hold stability rather than candidate discovery.

## Next Step
Try a different hold/stability strategy on the same geometry, or move on to the other algorithm families for a comparison sweep if the aim is broader ranking rather than more SPSA tuning.

## Notes
This is a hardware-only search on the new 5 m source geometry.
