# Experiment: realtime algorithm hardware sweep

## Status
- `done`
- Start time: 2026-06-02:06-37-00
- End time: 2026-06-02:06-52-00

## Purpose
Compare the runtime realtime ANC controller families on live Mac hardware using the existing `noise_canceller.py` hardware path.

## Hypothesis
The repo-native realtime controller and the `nlms` / `rls` / `ap` variants will separate enough on the live hardware path to justify which one should receive more development time.

## Control
The current repo-native realtime controller using the same device pair and run shape.

## Variable
Runtime realtime controller family:
- `builtin`
- `nlms`
- `rls`
- `ap`

## Primary Metric
`estimated_reduction_db` and `control_mic_reduction_db` from the realtime `noise_canceller.py` report, plus clipping and convergence indicators.

## Stop Condition
Stop after each realtime algorithm has been run once with the same device pair and comparable run settings.

## Setup
- Hardware path: Mac microphone and Mac speakers
- Input device: `MacBook Pro Microphone`
- Output device: `MacBook Pro Speakers`
- Repo entry point: `src/noise_canceller.py`
- Commit hash: current working tree before this run

## Run Command
Run `src/noise_canceller.py` in realtime mode against `MacBook Pro Microphone` / `MacBook Pro Speakers` with:
`--duration 2 --sample-rate 44100 --realtime-algorithm builtin|nlms|rls|ap`

## Procedure
1. Run the realtime hardware benchmark once per algorithm family.
2. Keep the run shape and device pair fixed across trials.
3. Record the resulting metrics and any clipping or instability.
4. Rank the algorithms by the same comparison rule used in the simulation sweep.

## Expected Failure Mode
The realtime algorithm family does not separate clearly enough on the live hardware path, or ambient conditions make the comparison noisy and require a follow-up run.

## Artifacts
- `runs/.../report.json`
- `runs/.../mic_recording.wav`
- `runs/.../speaker_output.wav`

## Results
- A short 2-second realtime sweep completed for all four algorithms.
- `builtin` was the least bad result at `-2.49 dB` estimated reduction.
- `nlms` was much worse at `-11.66 dB`.
- `rls` was unstable, with huge weight growth and `-2.59 dB` reduction.
- `ap` was also poor at `-6.86 dB`.
- The realtime harness is usable at the shorter sample rate/duration, but none of the realtime variants produced a positive reduction in this quick pass.

## Decision
- `proceed`

## Conclusion
The realtime family is not yet a win on this hardware path. The quick run is enough to separate the least-bad baseline from the worse variants.

## Next Step
Use the short realtime ranking as a negative control and focus the final synthesis on the stronger tone/path-aware branches.

## Notes
The path-aware tone controller and the calibration-seeded quiet-spot SPSA belong to separate hardware comparison notes because they use different entry points and metrics.
