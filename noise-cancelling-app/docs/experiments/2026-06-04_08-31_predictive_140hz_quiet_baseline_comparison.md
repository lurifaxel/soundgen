# Experiment: Predictive 140 Hz quiet baseline comparison

## Status
- `done`
- Start time: 2026-06-04 08:31 UTC
- End time: 2026-06-04 08:33 UTC

## Purpose
Compare the tuned continuous predictive `140 Hz` hold against the frozen-hold baseline on the quiet `0.06` source setting using the current JBL / Mac / Android setup.

## Hypothesis
If the predictive tracker keeps the amplitude seed stable and uses a shorter, more conservative phase horizon, it should preserve more of the quiet-spot reduction through the final hold than the previous tracker.

## Control
Same deterministic prep, same JBL Flip 5 source, same MacBook Pro Speakers anti path, same `140 Hz` source baseline at `0.06`.

## Variable
Predictive hold with a conservative phase horizon, locked amplitude during the hold, and bounded health-diagnostic retries in the wrapper.

## Primary Metric
Whether the predictive hold beats the frozen-hold baseline on the final `140 Hz` hold, while still staying within the quiet source baseline.

## Setup
- Source: `JBL Flip 5`
- Anti: `MacBook Pro Speakers`
- Signal type: `140 Hz`
- Source amplitude: `0.06`
- Diagnostic anti amplitude: `0.018`
- Predictive launcher: `scripts/run_phone_predictive_140hz.py`
- Predictive hold tuning:
  - horizon `0.15 s`
  - amplitude step `0.0025`
  - conservative phase/stability gating in the tracker

## Run Command
`./.venv/bin/python scripts/run_phone_predictive_140hz.py --source-output-device "JBL Flip 5" --anti-output-device "MacBook Pro Speakers" --source-amplitude 0.06 --diagnostic-anti-amplitude 0.018`

## Procedure
1. Run deterministic prep.
2. Run the quiet health diagnostic, retrying boundedly if the source gate is marginal.
3. Inject the resulting authority report into the predictive search.
4. Run the continuous predictive hold.
5. Compare the final hold against the frozen-hold baseline attempt.

## Results
The conservative tracker held together much better than the previous version and the predictive launcher ran end to end. The final hold was still not strong enough to satisfy the success gate, but it remained positively reduced relative to the control trace.

Predictive run:
- `ok=false`
- `final_tone_reduction_db=1.0255605556014658`
- `best_tone_reduction_db=5.343305333105377`

Frozen baseline attempt:
- The matching baseline command at the same quiet `0.06` source setting did not clear the health gate after three bounded retries.
- That means the direct frozen-hold comparison at this exact quiet baseline is still not stable enough to treat as a fair apples-to-apples result.

Artifacts:
- Predictive summary: `runs/phone_predictive_140hz/20260604-083053_phone_experiment_summary.json`
- Predictive report: `runs/phone_predictive_140hz/20260604-083132_phone_quiet_spot_search/report.json`
- Baseline diagnostic failure: `runs/phone_source_authority/20260604-083338_phone_health_diagnostic/report.json`

## Conclusion
The long-term tracker tuning improved the final quiet `140 Hz` hold substantially, but the quiet `0.06` source setting is still too marginal for a reliable frozen baseline comparison on this physical setup. The remaining blocker is now the quiet source path itself, not the predictive wrapper or retry logic.

## Next Step
Either relax the quiet baseline slightly for a fair comparison, or accept that the current geometry is too marginal at `0.06` to support a deterministic predictive-vs-frozen comparison.
