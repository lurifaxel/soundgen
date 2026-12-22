# Experiment: 180 Hz fresh authority refresh

## Status
- `done`
- Start time: 2026-06-05 14:42 UTC
- End time: 2026-06-05 14:43 UTC

Approximate time spent on different stages in the experiment, e.g. diagnostics, waiting for phone GUI, etc. as seen in session transcripts.

- phase 1: deterministic phone/Mac prep
- phase 2: fresh 180 Hz authority diagnostic at quiet source amplitude

## Purpose
Refresh the 180 Hz authority report on the current geometry so the seed path has a current gain anchor instead of relying on the older morning report.

## Hypothesis
If the stale authority report is the reason the seed candidate is too weak or poorly scaled, then a fresh 180 Hz authority diagnostic will produce a materially different seed candidate and authority summary that can improve the next live validation.

## Control
- Same JBL / Mac / phone geometry
- Same quiet source amplitude
- Same authority diagnostic procedure

## Variable
- The authority report is remeasured now, rather than reusing the older report from earlier in the day

## Primary Metric
Authority candidate amplitude / phase and anti-vs-source gap at 180 Hz.

## Stop Condition
Stop once the diagnostic report is complete and the new authority candidate can be compared against the older report.

## Setup
- Device(s): JBL Flip 5 source, MacBook Pro Speakers anti-noise, Android phone as measurement mic
- Signal type: 180 Hz tone
- Control path: `scripts/run_phone_source_authority.py`
- Important parameters: quiet `0.04` source floor, anti amplitude sweep, current phone/mic session
- Source settings: JBL Flip 5 at the quiet `0.04` generated source level
- Anti-noise settings: MacBook Pro Speakers at the current known audible system volume
- Commit hash: pending
- Hardware check: verify the phone app is freshly relaunched and the mic meter is live before trusting the diagnostic

## Setup Command
`./.venv/bin/python scripts/prepare_phone_testbed.py`

## Run Command
`./.venv/bin/python scripts/run_phone_source_authority.py --frequencies-hz 180 --source-amplitude 0.04 --anti-amplitudes 0.03,0.06,0.09,0.12,0.18 --output-dir runs/phone_source_authority_fresh_180`

## Procedure
1. Inspect the target UI/device state.
2. Create or update this note.
3. Verify the actual hardware in use, and do not assume a device chain from memory or prior runs.
4. Run the smallest meaningful test.
5. Repeat only if the result is surprising or borderline.

## Expected Failure Mode
The fresh authority report looks similar to the older report, which would mean the gain anchor is not the missing piece.

## Artifacts
- `runs/phone_source_authority_fresh_180/report.json`
- `runs/phone_source_authority_fresh_180/*.wav`
- `runs/phone_source_authority_fresh_180/*.svg`

## Results
- Report: `runs/phone_source_authority_fresh_180/20260605-144318_phone_source_authority/report.json`
- `frequency_count = 1`
- `authority_count = 1`
- `all_have_authority = true`
- `anti_vs_source_db = 47.512883115495924`
- Best anti candidate: `180 Hz`, `0.18`, `23.099657084883308 deg`

## Decision
- `promote`

## Conclusion
- The fresh authority diagnostic produced a usable gain anchor.
- The phone chain and raw capture were both live.

## Next Step
- Validate the fresh authority candidate in a predictive run.

## Notes
This is a bounded diagnostic only; do not use the full quiet-spot search as a surrogate for the authority refresh.
