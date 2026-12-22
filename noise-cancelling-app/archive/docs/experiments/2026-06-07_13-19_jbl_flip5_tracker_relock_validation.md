# Experiment: JBL Flip 5 tracker relock validation

## Status
- `failed`
- Start time: 2026-06-07:13-19-47
- End time:   2026-06-07:13-20-50

Approximate time spent on different stages in the experiment, e.g. diagnostics, waiting for phone GUI, etc. as seen in session transcripts.

- phase 1: 1 min 0 s

## Purpose
Check whether the relock changes help the 180 Hz tracker after the JBL Flip 5 was reconnected.

## Hypothesis
If the tracker relocks through the current candidate phase and backs off amplitude on worsening tone, then the live hold should stay closer to the best candidate and improve the 5 s raw-tone reduction.

## Control
The existing 180 Hz predictive hold behavior and the same JBL / Mac / phone geometry.

## Variable
The relock path uses the current candidate phase, with relock amplitude decay already enabled.

## Primary Metric
Raw-tone reduction in the final 5 s hold.

## Stop Condition
Stop after one health diagnostic attempt and one direct live hold.

## Setup
- Device(s): JBL Flip 5, MacBook Pro Speakers, Android phone
- Signal type: 180 Hz predictive hold
- Control path: `scripts/run_phone_predictive_180hz.py`
- Important parameters: `--source-output-device "JBL Flip 5"`, `--anti-output-device "MacBook Pro Speakers"`, cached pointer setup, short health diagnostic defaults, relock amplitude decay
- Source settings: JBL Flip 5 visible to PortAudio; direct hold used `--source-amplitude 0.04` by default
- Anti-noise settings: MacBook Pro Speakers at the system volume set by prep; anti amplitude from the predictive runner
- Commit hash: working tree before commit
- Hardware check: `./.venv/bin/python scripts/prepare_phone_testbed.py` completed, and `sounddevice` could see `JBL Flip 5`

## Setup Command
`./.venv/bin/python scripts/prepare_phone_testbed.py`

## Run Command
`./.venv/bin/python scripts/run_phone_predictive_180hz.py --source-output-device "JBL Flip 5" --anti-output-device "MacBook Pro Speakers" --run-health-diagnostic --skip-prepare`
`./.venv/bin/python scripts/run_phone_predictive_180hz.py --source-output-device "JBL Flip 5" --anti-output-device "MacBook Pro Speakers" --skip-prepare`

## Procedure
1. Inspect the target UI/device state.
2. Create or update this note.
3. Verify the actual hardware in use, and do not assume a device chain from memory or prior runs.
4. Run the smallest meaningful test.
5. Repeat only if the result is surprising or borderline.

## Expected Failure Mode
The health gate still fails, or the final 5 s hold remains worse than control.

## Artifacts
- `runs/phone_testbed_setup/20260607-131858_phone_testbed_setup/setup_report.json`
- `runs/phone_source_authority/20260607-131921_phone_health_diagnostic/report.json`
- `runs/phone_predictive_180hz/20260607-131949_phone_quiet_spot_search/report.json`

## Results
- `sounddevice` could see `JBL Flip 5` again.
- The deterministic prep step succeeded.
- The health diagnostic at `0.06` then `0.10` source amplitude still failed the source visibility gate.
- The direct 5 s hold ran anyway, but it failed the success gate.
- Final report values:
  - `reduction_db = -16.98858692476906`
  - `tone_reduction_db = -16.98858692476906`
  - `final_reduction_db = -9.68837452439147`
  - `final_tone_reduction_db = -16.98858692476906`
  - `success_gate.ok = false`

## Decision
- `failed`

## Conclusion
Reconnecting the speaker restored PortAudio visibility, but the current live 180 Hz path still does not hold.

## Next Step
Tune the live source visibility path or return to software-only tracker work before another live hold.

## Notes
The health diagnostic is still too conservative for this geometry, even when the speaker is visible in `sounddevice`.
