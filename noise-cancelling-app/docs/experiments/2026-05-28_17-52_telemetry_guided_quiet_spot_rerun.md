# Experiment: Telemetry-guided quiet-spot rerun with baseline tone ranking

Filename convention: `YYYY-MM-DD_HH-MM_<readable-slug>.md` in UTC, timestamp first.

## Status
- `done`

## Purpose
Re-run the telemetry-guided quiet-spot search after wiring the baseline tone magnitude into the candidate ranking, so the phone telemetry actually affects the search order.

## Hypothesis
If the scorer compares each candidate's phone tone magnitude against the source-only baseline tone magnitude, then the ranking will better reflect real tone cancellation and choose a better `140 Hz` candidate than the earlier RMS-only run.

## Control
Same JBL Flip 5 / MacBook / Android geometry, same source frequency, same Mac anti-noise device, same phone telemetry path, same candidate set.

## Variable
The search now uses `tone_reduction_db` and `priority_score` derived from the phone's low-frequency telemetry plus the source-only baseline tone magnitude.

## Primary Metric
Best candidate priority score and final 10-second phone-measured reduction.

## Stop Condition
Stop if the scorer still fails to separate candidates meaningfully, or if the final hold is still worse than source-only control.

## Setup
- Device(s): MacBook Pro, JBL Flip 5, Android LG phone
- Signal type: `140 Hz` quiet-spot search
- Control path: Mac Python search script + phone heartbeat telemetry
- Important parameters: same as the previous run, but with baseline tone magnitude included in ranking
- Source settings: JBL source amplitude `0.16`
- Anti-noise settings: MacBook anti-noise amplitude/phase search over the same range as the prior run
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
  --required-success-sec 10
```

## Procedure
1. Inspect the current UI/device state.
2. Update this note before the rerun.
3. Run the same quiet-spot search with the new baseline-tone ranking.
4. Compare the selected candidate and final hold to the earlier telemetry-guided run.

## Expected Failure Mode
The baseline tone metric still does not give the search a better candidate, or the final hold still fails to beat control.

## Artifacts
- `runs/phone_quiet_spot_search/.../config.json`
- `runs/phone_quiet_spot_search/.../phone_mic_samples.jsonl`
- `runs/phone_quiet_spot_search/.../report.json`

## Results
The telemetry-guided search ranked candidates by phone tone magnitude plus baseline tone reduction, and the grid stage did identify a strong-looking `140 Hz / 0.09 / 0°` candidate with a `7.92 dB` tone reduction score.

However, the confirmation stage still picked the wrong winner because it was using RMS reduction instead of the new telemetry priority. The final hold therefore landed on `130 Hz / 0.06 / 315°`, which measured only `-3.11 dB` reduction for the 10-second hold and failed the success gate.

## Decision
- `tune`

## Conclusion
The telemetry-guided ranking is moving in the right direction, but confirmation must also use the same priority signal or it can override the better telemetry-ranked candidate.

## Next Step
Patch confirmation to choose by `priority_mean` / tone telemetry, then rerun the same search.

## Notes
This is still an algorithmic adjustment, not a harness rewrite.
