# Experiment: time-varying path growth replay

## Status
- `planned`
- Start time: 2026-12-28 20:05 UTC

## Purpose
Test whether a speaker-path drift after saved startup can reproduce the observed
hum estimate growth and phone increase.

## Control
Use a steady 120 Hz source, accurate fixed speaker path, saved startup probe,
and unchanged controller guard.

## Variable
At simulated 20 seconds, change the actual path gain by `1.53x`, delay by 48
samples, or both. Leave the controller's tested path stale until its normal
updates.

## Primary Metric
Late estimated hum level, guard time, and modeled microphone residual change in
the 12 to 16, 27 to 31, and 42 to 46 second windows.

## Stop Condition
Stop after one 48-second simulation per case. Do not tune thresholds.

## Setup
- Offline made-up Mac only. No hardware or audio devices.
- Source: steady 120 Hz, peak `0.0028`.
- Path changes are bounded around the observed `+3.69 dB` phone increase.
- Actual trace reference: `runs/always-on/20261228-194237-084115/report.json`.
- Commit at planning: 8b2f77f.

## Run Command
```bash
OPENBLAS_NUM_THREADS=1 ./.venv/bin/python - <<'PY'
```

The inline runner used `scripts.simulate_glide_full_test.make_live` and
`run_live`, with `drift=0`, `secondary=False`, and `two_rounds=False`. It saved
the initial `live.rig.ways()` tuple, then changed that function at simulated
`20 s`. Cases were fixed, gain `1.53x`, delay `48` samples, and gain plus delay.
The validated proxy was `20*log10(abs(1 + projection/PRIMARY))`, matching
`simulate_glide_full_test.primary_change` with `PRIMARY=0.0028`.

## Results
All four 48-second simulations completed without a controller stop except the
combined case, which entered hush at `28.4 s` after its residual fell.

| Case | Late estimated level | Hush | Proxy change, 27 to 31 s | Proxy change, 42 to 46 s |
| --- | ---: | --- | ---: | ---: |
| Fixed path | `0.00281` | none | `+4.46 dB` | `+4.46 dB` |
| Gain `1.53x` at 20 s | `0.00209..0.00281` | none | `+0.05 dB` | `0.00 dB` |
| 48-sample delay at 20 s | `0.00063..0.00281` | none | `+2.96 dB` | `-0.13 dB` |
| Gain and delay together | `0.00037..0.00281` | `28.4 s` | `0.00 dB` | `+2.54 dB` |

The first proxy was invalid because it used the saved ear setting instead of the
validated `simulate_glide_full_test` setting. Its positive fixed-path result is
not a control and is discarded.

Using the validated denominator, the accurate fixed-path control measured
`-6.92`, `-6.95`, and `-6.92 dB` in the three windows. The same timed `1.53x`
gain step measured `-6.92`, `-9.14`, and `-9.13 dB`. The gain step therefore
improved modeled cancellation and still did not produce an estimated hum rise
toward `0.00660`.

## Planned follow-up

Run only the existing 48-sample delay case and the combined `1.53x` gain plus
48-sample delay case. Use the same t20 change and validated denominator.

## Follow-up results

The delay-only case measured `-6.14 dB` in the 27 to 31 second window and
`-6.50 dB` in the 42 to 46 second window. Its late estimated hum stayed near
`0.00295`, with no hush.

The combined case measured `-9.49 dB` and `-8.91 dB` in those windows. Its late
estimated hum stayed near `0.00225`, with no hush.

These timing disturbances modestly changed the modeled reduction but did not
produce growth. They support only a limited timing-disturbance effect, not the
observed runaway or the phone's positive middle-window change.

## Decision
`discard` for this path-only explanation. The earlier unvalidated proxy results
must not be used as evidence.

## Conclusion
The sampled time-varying gain and delay changes did not reproduce the observed
growth. The combined change caused no hush in the corrected follow-up and did
not increase the simulated hum estimate. This does not rule out other drift
trajectories or physical echo behavior.

## Next Step
Use a trace of command echo or source phase that changes during the real run.
Do not tune the guard from these path-only cases.
