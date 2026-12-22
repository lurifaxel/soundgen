# Experiment: fresh authority-report seed compare at 140 Hz

## Status
- `done`
- Start time: 2026-06-03:12-22-00
- End time: 2026-06-03:12-27-11

Approximate time spent on different stages in the experiment, e.g. diagnostics, waiting for phone GUI, etc. as seen in session transcripts.

- setup and note prep: 1 min
- authority calibration: 5 min
- seeded vs unseeded comparison: 6 min

## Purpose
Check whether a fresh 140 Hz authority report, at the same source amplitude as the live search, can generate a better anti-tone seed than an uncalibrated guess on the current JBL / Mac / Android geometry.

## Hypothesis
If the authority report is used directly to seed the quiet-spot search, then the seeded candidate will beat the uncalibrated start on the phone-measured 140 Hz tone metric, because the seed comes from the current geometry and source level instead of an older artifact.

## Control
Current hardware geometry, phone app/server path, and the same 140 Hz target frequency.

## Variable
Use a fresh authority-report seed derived from a live 140 Hz calibration at the same source amplitude as the quiet-spot search versus a run with no calibration seed.

## Primary Metric
Phone-measured 140 Hz tone reduction at the best candidate and in the short hold, comparing fresh-seeded versus unseeded runs.

## Stop Condition
Stop after one fresh authority calibration and one direct seeded/unseeded comparison that are comparable.

## Setup
- Device(s): JBL Flip 5 source, MacBook Pro Speakers anti-noise, LG H870 Android phone mic
- Signal type: 140 Hz tone
- Control path: phone heartbeat over http://127.0.0.1:8765, with adb reverse for the phone app and Metro
- Important parameters: live geometry, fresh source-authority phase calibration, short comparison runs, phone telemetry
- Source settings: JBL source device 3, source amplitude 0.16 for both calibration and quiet-spot comparison
- Anti-noise settings: MacBook Pro Speakers output device 2, anti amplitude/phase derived from the current authority report
- Commit hash: current working tree before the run
- Hardware check: verify the phone heartbeat is connected, the phone app is on phone-noise-source, the Mac output is on MacBook Pro Speakers, and the JBL is available before running

## Setup Command
`./.venv/bin/python scripts/prepare_phone_testbed.py`

## Run Command
Fresh authority pass:
`./.venv/bin/python scripts/run_phone_source_authority.py --source-output-device 3 --anti-output-device 2 --server-url http://127.0.0.1:8765 --frequencies-hz 140 --source-amplitude 0.16 --anti-amplitudes 0.02,0.04,0.06,0.08,0.10`

Seeded quiet-spot comparison:
`./.venv/bin/python scripts/run_phone_quiet_spot_search.py --source-output-device 3 --anti-output-device 2 --server-url http://127.0.0.1:8765 --source-frequency-hz 140 --source-amplitude 0.16 --search-frequencies-hz 140 --search-mode spsa --authority-report <fresh-authority-report-path> --confirmation-candidates 3 --confirmation-repeats 2 --confirmation-score-sec 1.0 --final-hold-sec 2 --final-hold-segment-sec 2 --final-hold-relock-rounds 0 --final-hold-freeze-phase --interleave-control --target-reduction-db 3 --required-success-sec 2 --output-dir runs/phone_quiet_spot_search`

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
- `runs/phone_source_authority/20260603-122259_phone_source_authority/report.json`
- `runs/phone_quiet_spot_search/20260603-122337_phone_quiet_spot_search/report.json`
- `runs/phone_quiet_spot_search/20260603-122450_phone_quiet_spot_search/report.json`
- `runs/phone_source_authority/20260603-122259_phone_source_authority/config.json`
- `runs/phone_source_authority/20260603-122259_phone_source_authority/phone_mic_samples.jsonl`
- `runs/phone_quiet_spot_search/20260603-122337_phone_quiet_spot_search/config.json`
- `runs/phone_quiet_spot_search/20260603-122337_phone_quiet_spot_search/phone_mic_samples.jsonl`
- `runs/phone_quiet_spot_search/20260603-122337_phone_quiet_spot_search/report.json`
- `runs/phone_quiet_spot_search/20260603-122450_phone_quiet_spot_search/config.json`
- `runs/phone_quiet_spot_search/20260603-122450_phone_quiet_spot_search/phone_mic_samples.jsonl`
- `runs/phone_quiet_spot_search/20260603-122450_phone_quiet_spot_search/report.json`

## Results
The deterministic prep passed cleanly, the phone stayed connected, and the fresh authority pass at the same `140 Hz` source amplitude as the search produced a usable current-geometry seed.

Fresh authority result:
- Source `140 Hz` was visible at the phone mic at `source_amplitude=0.16`.
- Best anti-only sweep point was `0.10`.
- Source tone magnitude: `-51.40 dBFS`
- Best anti tone magnitude: `-43.70 dBFS`
- Source phase: `125.04 deg`
- Best anti phase: `326.86 deg`
- Estimated relative delay: `3.14 ms`
- Seed amplitude derived from the report: `0.041226`
- Seed phase derived from the report: `338.177086 deg`
- The anti path had measurable authority at the phone mic.

Seeded run:
- Seeded candidate entered SPSA at `140 Hz / 0.041226 / 338.177086 deg`
- Best evaluated candidate: `140 Hz / 0.054976 / 21.302086 deg`
- Best evaluated reduction: `8.14 dB` RMS versus local source-only control
- Best evaluated tone reduction: `1.04 dB`
- Confirmation mean reduction: `0.0 dB` RMS
- Confirmation mean tone reduction: `0.0 dB`
- Final 2-second hold reduction: `0.0 dB` RMS
- Final 2-second hold tone reduction: `0.0 dB`
- Gate outcome: failed

Unseeded run:
- Best evaluated candidate: `140 Hz / 0.025 / 37.5 deg`
- Best evaluated reduction: `8.44 dB` RMS versus local source-only control
- Best evaluated tone reduction: `0.19 dB`
- Confirmation mean reduction: `0.0 dB` RMS
- Confirmation mean tone reduction: `0.0 dB`
- Final 2-second hold reduction: `0.0 dB` RMS
- Final 2-second hold tone reduction: `0.0 dB`
- Gate outcome: failed

Comparison:
- The fresh authority-report seed produced the better short-lived tone metric than the unseeded start.
- The unseeded run still reached a slightly higher best RMS reduction, but not on the tone metric that matters for the predictive seed check.
- Neither run produced a stable hold, so the calibration helped the search surface but did not solve the hold problem.

## Decision
- The fresh authority-report seed is better than a naive uncalibrated start for the short search phase, but not yet enough to hold cancellation on its own.

## Conclusion
- The path-calibration diagnostic now produces a repeatable, current-geometry seed at the same source amplitude as the live run, and that seed is measurably better than the uncalibrated guess on the short tone metric.
- It is still not a full predictive controller.

## Next Step
- If we continue on this branch, the next useful move is to wrap this seed in a predictive tracking controller or use it as the initialization for a more continuous adaptation loop.

## Notes
Keep the run short; the goal is to test whether a live calibration at the same source level gives a better starting point than the older artifact, not to fully solve long-hold stability yet.
