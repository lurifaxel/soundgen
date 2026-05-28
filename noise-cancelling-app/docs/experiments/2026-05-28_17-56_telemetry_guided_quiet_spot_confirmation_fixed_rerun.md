# Experiment: Telemetry-guided quiet-spot rerun with confirmation fixed

Filename convention: `YYYY-MM-DD_HH-MM_<readable-slug>.md` in UTC, timestamp first.

## Status
- `done`

## Purpose
Verify that the quiet-spot search keeps the telemetry-ranked winner through confirmation when confirmation also uses the same priority signal.

## Hypothesis
If confirmation selects by telemetry priority instead of raw RMS reduction, then the `140 Hz` telemetry winner will survive the full search pipeline and the final hold will improve.

## Control
Same JBL Flip 5 / MacBook / Android geometry, same source and anti-noise devices, same candidate set, same source amplitude.

## Variable
Confirmation now prefers `priority_mean` / tone-telemetry ranking rather than RMS reduction.

## Primary Metric
Final 10-second phone-measured reduction and the candidate selected after confirmation.

## Stop Condition
Stop if confirmation still overrides the telemetry-ranked candidate or if the final hold remains worse than source-only control.

## Setup
- Device(s): MacBook Pro, JBL Flip 5, Android LG phone
- Signal type: `140 Hz` quiet-spot search
- Control path: Mac Python search script plus phone telemetry
- Important parameters: same search as the prior run, but with confirmation tied to the new telemetry priority
- Source settings: JBL source amplitude `0.16`
- Anti-noise settings: MacBook anti-noise amplitude/phase search over the same range as before
- Commit hash: current working tree before this rerun
- Hardware check: confirm the phone heartbeat is live and the JBL is visible in the Mac audio device list before starting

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
  --required-success-sec 10
```

## Procedure
1. Inspect the current UI/device state.
2. Update this note before the rerun.
3. Run the same telemetry-guided quiet-spot search with confirmation fixed.
4. Compare the selected candidate and final hold to the prior run.

## Expected Failure Mode
The confirmation step still fails to preserve the telemetry-ranked winner, or the final hold still does not beat source-only control.

## Artifacts
- `runs/phone_quiet_spot_search/.../config.json`
- `runs/phone_quiet_spot_search/.../phone_mic_samples.jsonl`
- `runs/phone_quiet_spot_search/.../report.json`

## Results
The telemetry-ranked winner survived confirmation this time.

Best confirmed candidate:
- `140 Hz`
- amplitude `0.09`
- phase `180°`

Final 10-second hold:
- `rms_mean_dbfs`: about `-27.6 dBFS`
- `reduction_db`: about `1.69 dB`

This is better than the earlier negative result, but still far below the `6 dB for 10 s` threshold.

## Decision
- `tune`

## Conclusion
Confirmation must use the same telemetry priority as the grid/adaptive search. With that fixed, the run became directionally better, but the current geometry still does not produce enough reduction to satisfy the goal.

## Next Step
Try the same telemetry-guided search again with `interleave_control` enabled so each candidate is compared against a local source-only control window.

## Notes
This specifically tests the handoff between telemetry ranking and confirmation. The search itself is already using the richer phone feedback.
