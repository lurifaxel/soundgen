# Experiment: Telemetry-guided quiet-spot rerun with interleaved control

Filename convention: `YYYY-MM-DD_HH-MM_<readable-slug>.md` in UTC, timestamp first.

## Status
- `done`

## Purpose
Check whether interleaving a local source-only control window with each candidate improves the telemetry-guided quiet-spot search enough to get closer to the `6 dB for 10 s` target.

## Hypothesis
If every candidate is compared against a nearby source-only control window, then the phone telemetry will be less drift-prone and the search will pick a more accurate anti-noise setting.

## Control
Same JBL Flip 5 / MacBook / Android geometry, same source frequency, same amplitude range, same telemetry-guided ranking and confirmation logic.

## Variable
`interleave_control` is enabled for the candidate scoring and confirmation windows.

## Primary Metric
Final 10-second phone-measured reduction.

## Stop Condition
Stop if interleaved control does not improve the final hold or if it clearly adds drift/noise without benefit.

## Setup
- Device(s): MacBook Pro, JBL Flip 5, Android LG phone
- Signal type: `140 Hz` quiet-spot search
- Control path: Mac Python search script plus phone telemetry
- Important parameters: same as the previous telemetry-guided search, but with local source-only controls around each candidate
- Source settings: JBL source amplitude `0.16`
- Anti-noise settings: same amplitude/phase search space
- Commit hash: current working tree before the rerun
- Hardware check: verify the phone heartbeat is live and the JBL is visible in the Mac audio device list before starting

## Run Command
```bash
./.venv/bin/python scripts/run_phone_quiet_spot_search.py \
  --source-output-device 3 \
  --anti-output-device 2 \
  --server-url http://127.0.0.1:8765 \
  --source-frequency-hz 140 \
  --source-amplitude 0.16 \
  --search-frequencies-hz 140 \
  --search-amplitudes 0.03,0.06,0.09,0.12 \
  --search-phases-deg 0,90,180,270 \
  --search-mode adaptive \
  --adaptive-rounds 1 \
  --settle-sec 0.6 \
  --source-warmup-sec 8 \
  --score-sec 1.0 \
  --baseline-sec 1.5 \
  --final-hold-sec 10 \
  --final-control-sec 10 \
  --confirmation-candidates 2 \
  --confirmation-repeats 1 \
  --confirmation-score-sec 1.0 \
  --target-reduction-db 6 \
  --required-success-sec 10 \
  --interleave-control
```

## Procedure
1. Inspect the current UI/device state.
2. Update this note before the rerun.
3. Run the same search with `interleave_control` enabled.
4. Compare the final hold and the selected candidate against the prior telemetry-guided run.

## Expected Failure Mode
Interleaving control still does not produce a useful `140 Hz` quiet spot, or it makes the scoring too noisy to trust.

## Artifacts
- `runs/phone_quiet_spot_search/.../config.json`
- `runs/phone_quiet_spot_search/.../phone_mic_samples.jsonl`
- `runs/phone_quiet_spot_search/.../report.json`

## Results
The interleaved-control pass produced the best result so far from the telemetry-guided search.

Best confirmed candidate:
- `140 Hz`
- amplitude `0.12`
- phase `180°`

Final 10-second hold:
- control: about `-25.90 dBFS`
- candidate: about `-26.49 dBFS`
- reduction: about `0.59 dB`

That is a real improvement over the earlier telemetry-guided runs, but still far below the `6 dB for 10 s` goal.

## Decision
- `tune`

## Conclusion
Interleaved control helped the telemetry-guided search produce the strongest result so far, but the current geometry and hardware still do not reach the target. The next promising step is to move from search tuning to a calibration path that can seed a better initial phase/amplitude.

## Next Step
Start secondary-path calibration for the 140 Hz path, then feed that into the search.

## Notes
This is the same algorithmic path, just with a closer source-only control window around each candidate.
