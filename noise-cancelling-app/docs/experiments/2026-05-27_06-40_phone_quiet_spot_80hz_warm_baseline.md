# Experiment: Phone quiet spot 80 Hz warm baseline

## Status
- `done`

## Purpose
Repeat the 80 Hz phone-feedback quiet-spot search after warming the JBL source so the baseline is not polluted by phone mic startup ramp.

## Hypothesis
If the source-only baseline is measured after a 6s warmup, then candidate reductions will be scored more fairly and at least one candidate may reduce phone mic RMS below the warm baseline.

## Control
Same JBL source device, MacBook anti-noise device, LG H870 phone mic, and candidate grid as the first search.

## Variable
Add `--source-warmup-sec 6` before baseline scoring.

## Primary Metric
Best candidate `reduction_db` and final hold `reduction_db` versus the warmed source-only baseline.

## Stop Condition
Stop after the small grid and a 4s final hold. If the metric still drifts monotonically, switch to interleaved source-only control scoring.

## Setup
- Device(s): JBL Flip 5 output device `3`; MacBook Pro Speakers anti-noise output device `2`; LG H870 Android phone feedback mic.
- Signal type: source fixture is 80 Hz sine from JBL at amplitude `0.16`.
- Control path: phone app connected over `adb reverse` to `http://127.0.0.1:8765`.
- Important parameters: `source_warmup_sec=6`, `settle_sec=0.8`, `score_sec=1.2`, `baseline_sec=2`, `final_hold_sec=4`.
- Commit hash: `76a0670`.
- Hardware check: `/api/phone-heartbeat` reported `screen=phone-noise-source`, connected state, and mic telemetry before run.

## Run Command
```bash
.venv/bin/python scripts/run_phone_quiet_spot_search.py \
  --source-output-device 3 \
  --anti-output-device 2 \
  --server-url http://127.0.0.1:8765 \
  --source-frequency-hz 80 \
  --source-amplitude 0.16 \
  --search-frequencies-hz 60,80,100 \
  --search-amplitudes 0.03,0.06,0.09 \
  --search-phases-deg 0,90,180,270 \
  --source-warmup-sec 6 \
  --settle-sec 0.8 \
  --score-sec 1.2 \
  --baseline-sec 2 \
  --final-hold-sec 4
```

## Procedure
1. Inspect the target UI/device state.
2. Create or update this note.
3. Verify the actual hardware in use, and do not assume a device chain from memory or prior runs.
4. Run the smallest meaningful test.
5. Repeat only if the result is surprising or borderline.

## Expected Failure Mode
No candidate improves the warmed baseline, or scores drift steadily with candidate order rather than candidate settings.

## Artifacts
- `runs/phone_quiet_spot_search/20260527-064125_phone_quiet_spot_search/config.json`
- `runs/phone_quiet_spot_search/20260527-064125_phone_quiet_spot_search/phone_mic_samples.jsonl`
- `runs/phone_quiet_spot_search/20260527-064125_phone_quiet_spot_search/report.json`

## Results
Warming fixed the polluted baseline but did not produce meaningful cancellation:

- Warm source-only baseline RMS mean: `-18.83 dBFS`
- Best candidate: `80 Hz`, amp `0.09`, phase `270`
- Best candidate score: `-19.58 dBFS`, reduction `0.75 dB`
- Final hold score: `-19.64 dBFS`, reduction `0.81 dB`
- `success_10db_for_10s=false`

The score improved slowly across candidate order even when candidate frequency/phase changed, so drift/AGC still confounds the metric.

## Decision
- `tune`

## Conclusion
The phone-feedback loop is running, but a single warmed baseline is not reliable enough for optimization. The next runner must score each candidate against a nearby source-only control.

## Next Step
Implement interleaved off/on scoring: source-only control immediately before each anti-noise candidate, then compute candidate reduction against that local control.

## Notes
This still uses a short score window; it is meant to validate the search loop, not prove the final 10 dB for 10s target.
