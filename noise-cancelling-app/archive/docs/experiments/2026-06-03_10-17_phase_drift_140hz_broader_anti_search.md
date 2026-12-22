# Experiment: phase drift 140 Hz broader anti search

## Status
- `done`
- Start time: 2026-06-03:10-17-00
- End time: 2026-06-03:10-23-00

Approximate time spent on different stages in the experiment, e.g. diagnostics, waiting for phone GUI, etc. as seen in session transcripts.

- setup and note prep: 2 min
- deterministic setup run: 3 min
- experiment run: 16 min
- review and writeup: 4 min

## Purpose
Check whether a broader anti-tone amplitude search can produce a durable `6 dB` for `6 s` hold under small source phase drift on the current JBL / Mac / Android setup.

## Hypothesis
If the anti-tone search is allowed to explore larger amplitudes and a wider candidate grid, then the controller can find a stronger quiet spot that survives the 6-second hold even when the source phase drifts slowly.

## Control
Same hardware, same `140 Hz` source tone, same source amplitude `1.0`, same smaller phase drift as the previous run.

## Variable
Widen the anti-tone candidate amplitude search space.

## Primary Metric
Tone reduction at the phone mic during a `6 s` hold, with success defined as at least `6 dB` reduction.

## Stop Condition
Stop if the broader search still cannot hold a positive reduction for the full window, or if the anti-tone becomes obviously too loud or unstable.

## Setup
- Device(s): JBL Flip 5 source, MacBook anti-noise output, LG H870 Android phone mic
- Signal type: `140 Hz` tone with phase drift
- Control path: `adb reverse` to `http://127.0.0.1:8765`
- Important parameters: smaller source phase drift, broader anti-tone search, calibration-seeded SPSA, 6-second hold
- Source settings: JBL output device `3`, source amplitude `1.0`, phase drift enabled
- Anti-noise settings: MacBook Pro Speakers output device `2`, widened anti-tone amplitude range, anti-tone amplitude/phase searched by the harness
- Commit hash: current working tree before the run
- Hardware check: verify the phone heartbeat, mic meter, JBL visibility, and Mac output devices before the run

## Setup Command
```bash
./.venv/bin/python scripts/prepare_phone_testbed.py
```

## Run Command
```bash
./.venv/bin/python scripts/run_phone_quiet_spot_search.py \
  --source-output-device 3 \
  --anti-output-device 2 \
  --server-url http://127.0.0.1:8765 \
  --source-frequency-hz 140 \
  --source-amplitude 1.0 \
  --source-variance-mode phase_drift \
  --source-phase-drift-deg 10 \
  --source-phase-drift-rate-hz 0.05 \
  --search-frequencies-hz 140 \
  --search-amplitudes 0.03,0.06,0.09,0.12,0.15,0.18,0.24,0.30 \
  --search-phases-deg 0,45,90,135,180,225,270,315 \
  --search-mode adaptive \
  --adaptive-rounds 2 \
  --adaptive-amplitude-step 0.06 \
  --adaptive-phase-step-deg 45 \
  --adaptive-step-decay 0.5 \
  --max-search-amplitude 0.3 \
  --secondary-path-ir runs/mac_tone_benchmark/round_03/probe/20260602-084721/secondary_path_ir.npy \
  --interleave-control \
  --final-hold-sec 6 \
  --required-success-sec 6 \
  --target-reduction-db 6
```

## Procedure
1. Inspect the target UI/device state.
2. Create or update this note.
3. Verify the actual hardware in use, and do not assume a device chain from memory or prior runs.
4. Run the deterministic prep command.
5. Run the broader anti-tone search under the smaller phase drift.
6. Repeat only if the result is surprising or borderline.

## Expected Failure Mode
The broader search still collapses to a near-zero hold because the current hold logic is not robust enough for even gentle phase movement.

## Artifacts
- `runs/phone_quiet_spot_search/.../config.json`
- `runs/phone_quiet_spot_search/.../phone_mic_samples.jsonl`
- `runs/phone_quiet_spot_search/.../report.json`

## Results
The broader anti-tone search still did not clear the gate.

- Best confirmed candidate: `140 Hz / 0.06 / 180 deg`
- Final 6-second hold tone reduction: `-0.319 dB`
- Final 6-second hold RMS reduction: `1.36 dB`
- Success gate: `6 dB for 6 s`
- Outcome: failed

The wider amplitude search and adaptive rounds found a few local pockets, but the final hold stayed close to neutral and did not become durable.

## Decision
- `tune`

## Conclusion
The broader anti-tone search was a useful check, but it did not make the phase-drift controller robust enough for the current geometry. The failure looks like a hold-stability problem, not just a search-range problem.

## Next Step
Try a different stabilization strategy or a slower phase-drift variant rather than repeating the same hold logic with the same search family.

## Notes
This follow-up keeps the phase drift gentle but opens up the anti-tone search space to test whether the earlier failures were due to search range rather than the drift itself.
