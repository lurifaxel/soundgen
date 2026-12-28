# Experiment: timed secondary source fixture

## Status
- `done`. Started 2026-12-28 14:10 UTC. Completed 2026-12-28 18:42 UTC.

## Purpose
Make the secondary speaker check overlap the late glide window reproducibly.

## Hypothesis
A timed source onset can place the full speaker test near 41 to 43 seconds of controller time.

## Control
Use matched steady and glide sources without the secondary.

## Variable
Add a softly ramped 93 Hz tone to otherwise identical sources.

## Primary Metric
Record the simulated full-test start and end against controller time.

## Stop Condition
Run the timing check without hardware. Stop at 48 simulated seconds or a controller stop.

## Setup
Use the existing glide WAV and scaled simulated speaker path. The source clock is six seconds ahead of the controller.
The source onset is configurable. Generated WAV files stay outside Git unless explicitly deployed.

## Run Command
`OPENBLAS_NUM_THREADS=1 ./.venv/bin/python -m scripts.make_glide_fixtures --secondary-hz 93 --check-timing`

Use `--secondary-hz 107` for the matched 107 Hz variant.

For a two-round test that completes before the post-test window, use:
`OPENBLAS_NUM_THREADS=1 ./.venv/bin/python -m scripts.make_glide_fixtures --secondary-hz 93 --onset 19 --check-timing`

## Artifacts
`scripts/make_glide_fixtures.py` and generated WAV files under `runs/glide-fixtures/`.

## Results
The generator defaults to source onset 24.0 s and prints its controller-clock mapping.
The source reaches the controller at 18.0 s. The full secondary speaker test starts at 33.85 s.
The check now runs controls and timed sources separately.

| Source | Secondary | One-round test | Two-round test |
| --- | ---: | --- | --- |
| steady or glide | none | no late test | no late test |
| steady or glide | 93 Hz | 33.85 to 41.10 s | 33.85 to 46.90 s |
| steady or glide | 107 Hz | 33.85 to 41.10 s | 33.85 to 46.90 s |

The early startup test is 3.00 to 4.85 s in every case. Each frequency produces matched
steady/glide WAVs, alone and with the softly ramped weak secondary.

The default one-round case leaves 42 to 46 s after the test. The default two-round case does not:
it is still running through 46.90 s. The alternate onset 19.0 s places the two-round test at
28.85 to 41.90 s, leaving the same post-test window.

## Decision
The controls had only the early startup test. Both timed frequencies had the late full test.
The offline timing check completed without hardware or network. Generated WAVs remain outside Git.

## Conclusion
Source onset 24.0 s reliably places the weak 93 or 107 Hz fixture's full test from 33.85 to 41.10 s.
This leaves the 42 to 46 s post-test window for one-round measurement. The matched controls do not
trigger that late test in the offline model. Use onset 19.0 s for a two-round measurement in the
same post-test window.

## Next Step
Verify the selected fixture on the remote player after deployment and preflight.
