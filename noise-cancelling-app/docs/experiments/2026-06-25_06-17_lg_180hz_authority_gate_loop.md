# Experiment: LG 180 Hz authority gate loop

## Status
- `done`
- Start time: 2026-06-25 06:17 UTC
- End time: 2026-06-25 06:55 UTC

Approximate time spent on different stages in the experiment:

- harness and tests: 20 min
- corrected authority reruns: 15 min
- post-move rebaseline: 2 min

## Purpose
Find one physically viable tone condition for the current MacBook/JBL/phone setup before any quiet-spot controller search runs.

## Hypothesis
If the authority sweep uses fresh target-tone telemetry, then one viable pre-search condition should survive repeat checks on the current geometry.

## Control
Keep the current phone, JBL, Mac output path, and phone heartbeat path fixed during each bounded pass.

## Variable
Sweep frequency, source amplitude, and anti amplitude until one condition passes or the gate explains why none do.

## Primary Metric
Whether a candidate condition passes the authority thresholds and yields a machine-readable recommendation.

## Stop Condition
Stop when the run can recommend one viable condition for the next goal, or when the failures are clear enough to stop.

## Setup
- Device(s): current MacBook, JBL source, Mac anti-noise output, Android phone mic
- Signal type: low-frequency tone authority check
- Control path: `scripts/run_phone_source_authority.py`
- Important parameters: fresh prep, source-over-ambient target band, anti-vs-source gap, repeat variation, freshness, clipping
- Source settings: JBL device and generated source amplitude will be confirmed from the run
- Anti-noise settings: Mac output device and amplitude sweep will be confirmed from the run
- Commit hash: current branch state before the authority pass
- Hardware check: rerun deterministic phone testbed prep before any bounded run

## Setup Command
`./.venv/bin/python scripts/prepare_phone_testbed.py`

## Run Command
`./.venv/bin/python scripts/run_phone_source_authority.py --source-output-device "JBL Flip 5" --anti-output-device "MacBook Pro Speakers" --frequencies-hz 140,180,200 --source-amplitude 0.04 --anti-amplitudes 0.03,0.06,0.09,0.12,0.18 --output-dir runs/phone_source_authority`

## Procedure
1. Inspect the target UI/device state.
2. Create or update this note.
3. Verify the actual hardware in use, and do not assume a device chain from memory or prior runs.
4. Run the smallest meaningful test.
5. Repeat only if the result is surprising or borderline.

## Expected Failure Mode
The source remains too weak, the anti path stays too far below source, the repeat spread is too large, or telemetry freshness cannot be trusted.

## Artifacts
- `runs/phone_source_authority/.../report.json`
- `runs/phone_source_authority/.../phone_mic_samples.jsonl`

## Results
- Added a bounded authority-gate loop that runs deterministic prep, repeats health diagnostics, and writes a machine-readable recommendation report.
- The loop now uses corrected target-tone telemetry.
- The corrected `140 Hz @ 0.08` rerun collapsed to `0.0 dB` source-tone delta.
- The corrected `140 Hz @ 0.12` rerun also collapsed flat on the same geometry.
- A fresh post-move `140 Hz @ 0.12` rebaseline gave `-10.725202494735882 dB` source-tone delta.
- No corrected run produced a phone-visible source or anti path.
- A broader post-move sweep over `120`, `140`, `160`, and `180 Hz` at `0.12` and `0.18` also failed.
- Every completed candidate stayed at `0.0 dB` source-over-ambient tone delta.
- The only anomaly was `160 Hz @ 0.18`, which lit the anti path only and failed repeat stability.

## Decision
- `discard`

## Conclusion
- The authority loop now exists and is test-backed.
- The earlier `0.08` branch was not real authority.
- The corrected target-tone path shows the blocker is physical source visibility.
- The current geometry has no passing pre-search condition yet.
- The current setup now has a clear machine-readable failure report with reject reasons.

## Next Step
Re-establish one phone-visible source condition on the current geometry before any quiet-spot or `180 Hz` algorithm work resumes.

## Notes
- This goal is about finding the next viable condition, not tuning quiet-spot cancellation.
- Hardware moved again before the final rebaseline, so older geometry-specific positives are stale.
- The broad post-move sweep is recorded in `docs/experiments/2026-06-25_06-59_lg_post_move_authority_broad_sweep.md`.
