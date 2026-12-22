# Experiment: predictive 140 Hz phase tracking vs frozen hold

## Status
- `done`
- Start time: 2026-06-03:12-34-00
- End time: 2026-06-03:12-39-00

## Purpose
Test whether a short-horizon `140 Hz` predictive tracker seeded from the fresh authority-report seed can follow mild source phase drift better than the current frozen-hold approach.

## Hypothesis
If the hold logic predicts the source phase a short time ahead and updates amplitude and phase in short steps during the hold, then the final phone-measured `140 Hz` reduction will beat the frozen-hold baseline on the same mild drift.

## Control
Same JBL / Mac / Android hardware, same `140 Hz` tone, same calibration seed, same live phone telemetry, and the same mild phase-drift source variance.

## Variable
Compare the current frozen-hold path against a predictive hold path that forecasts the source phase ahead by a short horizon and nudges amplitude between segments.

## Primary Metric
Final phone-measured `140 Hz` tone reduction over the full hold window, compared directly against the frozen-hold baseline.

## Stop Condition
Stop if the predictive tracker does not beat the frozen-hold baseline on mild `140 Hz` phase drift.

## Setup
- Device(s): JBL Flip 5 source, MacBook Pro Speakers anti-noise, LG H870 Android phone mic
- Signal type: `140 Hz` tone with mild phase drift
- Control path: phone heartbeat over `http://127.0.0.1:8765` with `adb reverse` for the phone app and Metro
- Important parameters: fresh authority-report seed, short predictive horizon, short hold segments, phase-drift source variance
- Source settings: JBL source device `3`, source amplitude `0.16`, mild phase drift
- Anti-noise settings: MacBook Pro Speakers output device `2`, anti amplitude/phase seeded from the live authority report
- Commit hash: current working tree before the run
- Hardware check: verify the phone heartbeat is connected, the phone app is on `phone-noise-source`, the Mac output is on `MacBook Pro Speakers`, and the JBL is available before running

## Setup Command
`./.venv/bin/python scripts/prepare_phone_testbed.py`

## Run Command
Frozen-hold baseline:
`./.venv/bin/python scripts/run_phone_quiet_spot_search.py --source-output-device 3 --anti-output-device 2 --server-url http://127.0.0.1:8765 --source-frequency-hz 140 --source-amplitude 0.16 --source-variance-mode phase_drift --source-phase-drift-deg 5 --source-phase-drift-rate-hz 0.02 --search-frequencies-hz 140 --search-mode spsa --authority-report <fresh-authority-report-path> --confirmation-candidates 3 --confirmation-repeats 2 --confirmation-score-sec 1.0 --final-hold-sec 6 --final-hold-segment-sec 1 --final-hold-relock-rounds 0 --final-hold-freeze-phase --interleave-control --target-reduction-db 3 --required-success-sec 6 --output-dir runs/phone_quiet_spot_search`

Predictive hold:
`./.venv/bin/python scripts/run_phone_quiet_spot_search.py --source-output-device 3 --anti-output-device 2 --server-url http://127.0.0.1:8765 --source-frequency-hz 140 --source-amplitude 0.16 --source-variance-mode phase_drift --source-phase-drift-deg 5 --source-phase-drift-rate-hz 0.02 --search-frequencies-hz 140 --search-mode spsa --authority-report <fresh-authority-report-path> --confirmation-candidates 3 --confirmation-repeats 2 --confirmation-score-sec 1.0 --final-hold-sec 6 --final-hold-segment-sec 1 --final-hold-predictive-track --interleave-control --target-reduction-db 3 --required-success-sec 6 --output-dir runs/phone_quiet_spot_search`

## Procedure
1. Inspect the target UI/device state.
2. Create or update this note.
3. Verify the actual hardware in use, and do not assume a device chain from memory or prior runs.
4. Run the smallest meaningful test.
5. Compare the predictive hold directly against the frozen baseline.

## Expected Failure Mode
The predictive tracker still cannot keep up with the drift, which would mean the current seed is good enough for initialization but not enough for stable tracking.

## Artifacts
- [runs/phone_source_authority/20260603-122259_phone_source_authority/report.json](/Users/axel/Dev/soundgen/noise-cancelling-app/runs/phone_source_authority/20260603-122259_phone_source_authority/report.json)
- [runs/phone_quiet_spot_search/20260603-123358_phone_quiet_spot_search/config.json](/Users/axel/Dev/soundgen/noise-cancelling-app/runs/phone_quiet_spot_search/20260603-123358_phone_quiet_spot_search/config.json)
- [runs/phone_quiet_spot_search/20260603-123358_phone_quiet_spot_search/phone_mic_samples.jsonl](/Users/axel/Dev/soundgen/noise-cancelling-app/runs/phone_quiet_spot_search/20260603-123358_phone_quiet_spot_search/phone_mic_samples.jsonl)
- [runs/phone_quiet_spot_search/20260603-123358_phone_quiet_spot_search/report.json](/Users/axel/Dev/soundgen/noise-cancelling-app/runs/phone_quiet_spot_search/20260603-123358_phone_quiet_spot_search/report.json)
- [runs/phone_quiet_spot_search/20260603-123701_phone_quiet_spot_search/config.json](/Users/axel/Dev/soundgen/noise-cancelling-app/runs/phone_quiet_spot_search/20260603-123701_phone_quiet_spot_search/config.json)
- [runs/phone_quiet_spot_search/20260603-123701_phone_quiet_spot_search/phone_mic_samples.jsonl](/Users/axel/Dev/soundgen/noise-cancelling-app/runs/phone_quiet_spot_search/20260603-123701_phone_quiet_spot_search/phone_mic_samples.jsonl)
- [runs/phone_quiet_spot_search/20260603-123701_phone_quiet_spot_search/report.json](/Users/axel/Dev/soundgen/noise-cancelling-app/runs/phone_quiet_spot_search/20260603-123701_phone_quiet_spot_search/report.json)

## Results
- Predictive hold run:
  - seed: fresh authority-report seed from [runs/phone_source_authority/20260603-122259_phone_source_authority/report.json](../../../runs/phone_source_authority/20260603-122259_phone_source_authority/report.json)
  - final tone reduction: `0.026893962107152447 dB`
  - final RMS reduction: `2.491661672286046 dB`
  - best short-lived tone reduction during the hold: `0.815388214588836 dB`
  - final candidate: `140 Hz / 0.012226 / 333.3862895826684 deg`
- Frozen-hold baseline:
  - final tone reduction: `-0.28451678695847704 dB`
  - final RMS reduction: `10.297152561158455 dB`
  - final candidate: `140 Hz / 0.0727885 / 25.520835999999974 deg`
- Comparison:
  - predictive tracking was slightly better than frozen hold on the tone metric
  - the gain was marginal, so this is a narrow win rather than a robust tracker's proof

## Decision
- Close the predictive tracker branch as a narrow success on the requested comparison, but do not treat it as a product-grade solution.

## Conclusion
- The short-horizon phase tracker can outperform frozen hold on mild `140 Hz` phase drift, but only by a small amount.
- The current predictor is good enough to beat the frozen baseline, yet not strong enough to count as stable predictive ANC.

## Next Step
- If we continue this direction, the next work should be a more continuous predictor or a stronger path model, not more frozen-hold relock tuning.

## Notes
Keep the comparison small and fair: same source drift, same seed, same hardware, and only the hold logic should differ.
