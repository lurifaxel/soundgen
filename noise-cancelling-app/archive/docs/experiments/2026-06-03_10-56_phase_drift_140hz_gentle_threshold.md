# Experiment: phase drift 140 Hz gentle threshold

## Status
- `done`
- Start time: 2026-06-03:10-56-00
- End time: 2026-06-03:11-00-00

Approximate time spent on different stages in the experiment, e.g. diagnostics, waiting for phone GUI, etc. as seen in session transcripts.

- setup and note prep: 2 min
- deterministic setup run: 2 min
- experiment run: 5 min
- review and writeup: 2 min

## Purpose
Check whether a gentler source phase drift still collapses the current `140 Hz` quiet-spot hold, or whether there is a real tolerance boundary below the previously tested cases.

## Hypothesis
If the source phase drift is reduced further, then the current calibration-seeded SPSA hold will preserve at least `6 dB` for `6 s`, because the controller may already be close enough to tolerate a smaller phase perturbation.

## Control
Same JBL / Mac / Android hardware chain, same `140 Hz` base tone, same `source_amplitude=1.0`, same calibration-seeded quiet-spot path, same interleaved source-only control.

## Variable
Reduce the phase drift magnitude and rate to a gentler threshold test.

## Primary Metric
Tone reduction at the phone mic during a `6 s` hold, with success defined as at least `6 dB` reduction.

## Stop Condition
Stop if the gentler drift still collapses to near-zero reduction, or if the anti-tone becomes obviously too loud or unstable.

## Setup
- Device(s): JBL Flip 5 source, MacBook anti-noise output, LG H870 Android phone mic
- Signal type: `140 Hz` tone with phase drift
- Control path: `adb reverse` to `http://127.0.0.1:8765`
- Important parameters: gentler source phase drift, calibration-seeded SPSA, 6-second hold
- Source settings: JBL output device `3`, source amplitude `1.0`, phase drift enabled
- Anti-noise settings: MacBook Pro Speakers output device `2`, anti-tone amplitude/phase searched by the harness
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
  --source-phase-drift-deg 5 \
  --source-phase-drift-rate-hz 0.02 \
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
5. Run the gentler phase-drift threshold test.
6. Repeat only if the result is surprising or borderline.

## Expected Failure Mode
Even the gentler phase drift still collapses the final hold to near-zero reduction, which would suggest the remaining problem is hold stability rather than drift magnitude alone.

## Artifacts
- `runs/phone_quiet_spot_search/.../config.json`
- `runs/phone_quiet_spot_search/.../phone_mic_samples.jsonl`
- `runs/phone_quiet_spot_search/.../report.json`

## Results
The gentler phase-drift threshold test still did not clear the gate.

- Best confirmed candidate: `140 Hz / 0.3 / 0 deg`
- Final 6-second hold tone reduction: `-0.529 dB`
- Final 6-second hold RMS reduction: `-16.7 dB`
- Success gate: `6 dB for 6 s`
- Outcome: failed

The high-amplitude edge produced some local pocket behavior during the hold, but the aggregate 6-second result still collapsed below control rather than staying positive.

## Decision
- `tune`

## Conclusion
Even a gentler phase-drift setting did not make the current hold strategy durable enough. The remaining problem is not just drift magnitude; it is that the hold logic is still unstable under drift.

## Next Step
Try a materially different stabilization strategy or stop investing in this exact hold family if no better lock behavior appears.

## Notes
This run is intentionally a threshold test, not a new search family. It keeps the same controller shape and only reduces the phase-drift stress to see whether the system has any robustness margin at all.
