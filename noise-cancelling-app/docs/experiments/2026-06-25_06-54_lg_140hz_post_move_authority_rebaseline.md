# Experiment: LG 140 Hz post-move authority rebaseline

## Status
- `done`
- Start time: 2026-06-25 06:54 UTC
- End time: 2026-06-25 06:55 UTC

Approximate time spent on different stages in the experiment:

- deterministic prep: 1 min
- bounded health diagnostic: 1 min

## Purpose
Check whether the current post-move geometry still gives a phone-visible `140 Hz` source before any algorithm work resumes.

## Hypothesis
If the moved setup is still viable, then a bounded `140 Hz` health diagnostic at `0.12` source amplitude will show a clear positive source-tone delta.

## Control
Keep the LG phone, JBL source, Mac anti output, and deterministic prep flow fixed.

## Variable
Use the current post-move physical placement and rerun one bounded `140 Hz` diagnostic.

## Primary Metric
`source_tone_delta_db`

## Stop Condition
Stop after one bounded rerun unless the result is borderline.

## Setup
- Device(s): LG H870 phone, `JBL Flip 5`, `MacBook Pro Speakers`
- Signal type: `140 Hz` tone authority check
- Control path: `scripts/prepare_phone_testbed.py`, `scripts/run_phone_source_authority.py`
- Important parameters: `--health-diagnostic`, `--health-frequency-hz 140`, `--source-amplitude 0.12`, `--anti-amplitude 0.018`
- Source settings: `JBL Flip 5`, generated source amplitude `0.12`
- Anti-noise settings: `MacBook Pro Speakers`, anti amplitude started at `0.018` and retried at `0.0254`
- Commit hash: `c9895ab` plus local telemetry fix in `scripts/run_phone_source_authority.py`
- Hardware check: reran deterministic prep and confirmed `LG H870` over `adb`

## Setup Command
`./.venv/bin/python scripts/prepare_phone_testbed.py`

## Run Command
`./.venv/bin/python scripts/run_phone_source_authority.py --health-diagnostic --source-output-device "JBL Flip 5" --anti-output-device "MacBook Pro Speakers" --health-frequency-hz 140 --source-amplitude 0.12 --anti-amplitude 0.018`

## Procedure
1. Rerun deterministic prep.
2. Confirm the LG phone is connected and foregrounded.
3. Run one bounded `140 Hz` health diagnostic.
4. Compare target-tone deltas against the earlier false-positive branch.

## Expected Failure Mode
The moved setup no longer puts enough `140 Hz` energy at the phone, so source and anti both stay invisible.

## Artifacts
- `runs/phone_testbed_setup/20260625-065430_phone_testbed_setup/setup_report.json`
- `runs/phone_source_authority/20260625-065452_phone_health_diagnostic/report.json`
- `runs/phone_source_authority/20260625-065452_phone_health_diagnostic/phone_mic_samples.jsonl`
- `runs/phone_source_authority/20260625-065452_phone_health_diagnostic/health_diagnostic_summary.svg`

## Results
- Deterministic prep passed.
- `source_tone_delta_db` was `-10.725202494735882 dB`.
- `anti_tone_delta_db` was `0.0 dB`.
- `source_visible` was `false`.
- `anti_visible` was `false`.
- The anti retries up to `0.025425675803209577` did not change visibility.

## Decision
- `discard`

## Conclusion
The current post-move geometry does not have source authority at `140 Hz`.
Algorithm work is still blocked by physical visibility, not controller quality.

## Next Step
Re-establish one phone-visible source condition on the current geometry before any further `180 Hz` or cancellation search.

## Notes
- Earlier `0.08` authority optimism was a telemetry artifact from the wrong tone path.
- The latest rerun used the corrected target-tone telemetry path.
