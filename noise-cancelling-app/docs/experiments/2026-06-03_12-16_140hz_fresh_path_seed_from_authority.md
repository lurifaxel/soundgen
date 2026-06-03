# Experiment: 140 Hz fresh path seed from authority measurement

## Status
- `done`
- Start time: 2026-06-03:12-16-00
- End time: 2026-06-03:12-19-12

Approximate time spent on different stages in the experiment, e.g. diagnostics, waiting for phone GUI, etc. as seen in session transcripts.

- setup and note prep: 1 min
- authority calibration: pending
- seeded vs unseeded comparison: pending

## Purpose
Check whether a fresh, phone-measured 140 Hz authority pass can be used to derive a better anti-tone seed than the older IR artifact, on the current JBL / Mac / Android geometry.

## Hypothesis
If we derive the seed from the current phone-measured source phase and Mac anti phase at 140 Hz, then the seeded candidate will beat the unseeded start more clearly than the older IR-based seed, because the phase estimate comes from the current geometry.

## Control
Current hardware geometry, phone app/server path, and the same 140 Hz target frequency.

## Variable
Use a fresh calibration-derived seed from the current authority measurement versus a run with no calibration seed.

## Primary Metric
Phone-measured 140 Hz tone reduction at the best candidate and in the short hold, comparing fresh-seeded versus unseeded runs.

## Stop Condition
Stop after one fresh authority calibration and one direct seeded/unseeded comparison that are comparable.

## Setup
- Device(s): JBL Flip 5 source, MacBook Pro Speakers anti-noise, LG H870 Android phone mic
- Signal type: 140 Hz tone
- Control path: phone heartbeat over http://127.0.0.1:8765, with adb reverse for the phone app and Metro
- Important parameters: live geometry, fresh source-authority phase calibration, short comparison runs, phone telemetry
- Source settings: JBL source device 3, source amplitude 1.0 for calibration and 0.16 for the quiet-spot comparison
- Anti-noise settings: MacBook Pro Speakers output device 2, anti amplitude/phase derived from the current authority measurement
- Commit hash: current working tree before the run
- Hardware check: verify the phone heartbeat is connected, the phone app is on phone-noise-source, the Mac output is on MacBook Pro Speakers, and the JBL is available before running

## Setup Command
`./.venv/bin/python scripts/prepare_phone_testbed.py`

## Run Command
Fresh authority pass:
`./.venv/bin/python scripts/run_phone_source_authority.py --source-output-device 3 --anti-output-device 2 --server-url http://127.0.0.1:8765 --frequencies-hz 140 --source-amplitude 1.0 --anti-amplitudes 0.03,0.06,0.09`

Seeded quiet-spot comparison:
`./.venv/bin/python scripts/run_phone_quiet_spot_search.py --source-output-device 3 --anti-output-device 2 --server-url http://127.0.0.1:8765 --source-frequency-hz 140 --source-amplitude 0.16 --search-frequencies-hz 140 --search-mode spsa --seed-frequency-hz 140 --seed-amplitude 0.09 --seed-phase-deg 198.4461133527472 --confirmation-candidates 3 --confirmation-repeats 2 --confirmation-score-sec 1.0 --final-hold-sec 2 --final-hold-segment-sec 2 --final-hold-relock-rounds 0 --final-hold-freeze-phase --interleave-control --target-reduction-db 3 --required-success-sec 2 --output-dir runs/phone_quiet_spot_search`

Unseeded quiet-spot comparison:
`./.venv/bin/python scripts/run_phone_quiet_spot_search.py --source-output-device 3 --anti-output-device 2 --server-url http://127.0.0.1:8765 --source-frequency-hz 140 --source-amplitude 0.16 --search-frequencies-hz 140 --search-mode spsa --confirmation-candidates 3 --confirmation-repeats 2 --confirmation-score-sec 1.0 --final-hold-sec 2 --final-hold-segment-sec 2 --final-hold-relock-rounds 0 --final-hold-freeze-phase --interleave-control --target-reduction-db 3 --required-success-sec 2 --output-dir runs/phone_quiet_spot_search`

## Procedure
1. Inspect the target UI/device state.
2. Create or update this note.
3. Verify the actual hardware in use, and do not assume a device chain from memory or prior runs.
4. Run the smallest meaningful test.
5. Compare the fresh-seeded result against the unseeded guess.

## Expected Failure Mode
The fresh calibration does not materially improve the best candidate, which would imply the path estimate is still too weak or too noisy to justify the predictive seed.

## Artifacts
- `runs/phone_source_authority/20260603-121502_phone_source_authority/report.json`
- `runs/phone_quiet_spot_search/20260603-121531_phone_quiet_spot_search/report.json`
- `runs/phone_quiet_spot_search/20260603-121646_phone_quiet_spot_search/report.json`
- `runs/phone_source_authority/.../config.json`
- `runs/phone_source_authority/.../phone_mic_samples.jsonl`
- `runs/phone_source_authority/.../report.json`
- `runs/phone_quiet_spot_search/.../config.json`
- `runs/phone_quiet_spot_search/.../phone_mic_samples.jsonl`
- `runs/phone_quiet_spot_search/.../report.json`

## Results
The fresh phone authority pass was successful and produced a current-geometry phase estimate for `140 Hz`, but the resulting explicit seed did not clearly outperform the unseeded search on the tone metric or the final hold.

Key authority result:
- Source `140 Hz` was visible at the phone mic.
- Best anti-only measurement had measurable authority at the phone.
- The fresh phase estimate was derived from the current source/anti phase relationship, not from the older IR artifact.

Seeded run:
- Explicit seed candidate: `140 Hz / 0.09 / 198.4461133527472 deg`
- Best evaluated candidate: `140 Hz / 0.085 / 235.946113 deg`
- Best evaluated reduction: `-6.80 dB` RMS versus local source-only control
- Best evaluated tone reduction: `+2.03 dB`
- Confirmation mean reduction: `+16.76 dB` RMS
- Confirmation mean tone reduction: `-1.06 dB`
- Final 2-second hold reduction: `-10.47 dB` RMS
- Final 2-second hold tone reduction: `-0.23 dB`
- Gate outcome: failed

Unseeded run:
- Best evaluated candidate: `140 Hz / 0.05875 / 43.125 deg`
- Best evaluated reduction: `-0.03 dB` RMS versus local source-only control
- Best evaluated tone reduction: `+2.58 dB`
- Confirmation mean reduction: `+0.02 dB` RMS
- Confirmation mean tone reduction: `+0.09 dB`
- Final 2-second hold reduction: `-10.47 dB` RMS
- Final 2-second hold tone reduction: `-0.23 dB`
- Gate outcome: failed

Comparison:
- The fresh seed improved the RMS search surface and produced a stronger confirmation RMS, but it did not produce a better tone-reduction hold.
- The unseeded run had the better tone-reduction behavior in the short candidate and confirmation pass.
- Neither run produced a convincing predictive seed for the current geometry.

## Decision
Use the fresh phone-measured path estimate as a search aid only. It is not yet a reliable predictive seed for the current 140 Hz hold path.

## Conclusion
The fresh authority-derived seed is better than the older artifact as a geometry snapshot, but it still does not solve the hold problem or beat the unseeded search on the key tone metric.

## Next Step
If we continue on this branch, the next useful move is a more direct predictive-controller test or a different seed construction, not more tuning of the same hold logic.

## Notes
Keep the run short; the goal is to test whether a live calibration gives a better starting point than the older artifact, not to fully solve long-hold stability yet.
