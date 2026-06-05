# Experiment: 180 Hz predictive validation after raw-capture recovery

## Status
- `done`
- Start time: 2026-06-05 14:08 UTC
- End time: 2026-06-05 14:21 UTC

Approximate time spent on different stages in the experiment, e.g. diagnostics, waiting for phone GUI, etc. as seen in session transcripts.

- phase 1: prep and raw-capture recovery checks
- phase 2: bounded 180 Hz predictive rerun

## Purpose
Re-run the current 180 Hz predictive quiet-spot flow now that the phone raw-audio upload path is working again, so the final hold is scored from actual WAV artifacts instead of a dead capture path.

## Hypothesis
If the raw-capture path is healthy and the current 180 Hz controller is still viable in this geometry, then the rerun will produce real raw-audio scores for baseline, candidate, and final hold, and the final hold will be closer to a stable quiet spot than the earlier failure run.

## Control
- Same JBL / Mac / phone geometry
- Same quiet `180 Hz` source floor from the current predictive flow
- Same bounded predictive controller family and raw-audio scoring path

## Variable
- Fresh app lifecycle after the raw-capture recovery fix
- Re-run of the same 180 Hz predictive flow against the now-working capture path

## Primary Metric
Final hold raw-tone reduction vs source-only control, using raw WAV scoring.

## Stop Condition
Stop after the bounded rerun completes and the final hold is scored, then decide whether the controller needs a tighter update rule or whether the current candidate/seed is still unstable.

## Setup
- Device(s): JBL Flip 5 source, MacBook Pro Speakers anti-noise, Android phone as measurement mic
- Signal type: 180 Hz tone
- Control path: `scripts/run_phone_predictive_180hz.py`
- Important parameters: quiet `0.04` source floor, bounded predictive tracking, raw-audio scoring
- Source settings: JBL Flip 5 at the current quiet `0.04` generated source level
- Anti-noise settings: MacBook Pro Speakers at the current known audible system volume
- Commit hash: `20fbc88`
- Hardware check: verify the phone app is relaunched cleanly and the mic callback logs raw buffers before trusting the capture

## Setup Command
`./.venv/bin/python scripts/prepare_phone_testbed.py`

## Run Command
`./.venv/bin/python scripts/run_phone_predictive_180hz.py --source-output-device "JBL Flip 5" --anti-output-device "MacBook Pro Speakers"`

## Procedure
1. Inspect the target UI/device state.
2. Create or update this note.
3. Verify the actual hardware in use, and do not assume a device chain from memory or prior runs.
4. Run the smallest meaningful test.
5. Repeat only if the result is surprising or borderline.

## Expected Failure Mode
The final hold still collapses even though raw capture works, which would mean the controller still needs a tighter update rule or a better authority balance.

## Artifacts
- `runs/phone_predictive_180hz/.../report.json`
- `runs/phone_predictive_180hz/.../phone_mic_samples.jsonl`
- `runs/phone_predictive_180hz/.../prep/.../phone_raw_audio/*.wav`
- `runs/phone_predictive_180hz/.../prep/.../phone_raw_audio/*.json`

## Results
- The first two reruns still produced silent raw windows, which showed the capture path was healthy but the sample window was not landing on steady-state tone.
- After widening the raw-capture window to `0.5 s`, the predictive run finally produced non-silent raw WAVs.
- The raw-scored baseline was `-82.09 dBFS` at `180 Hz`.
- The raw-scored best candidate during the grid search was `-49.06 dBFS` versus a raw-scored local control of `-84.79 dBFS`, so the candidate was worse than control in the raw domain.
- The raw-scored final hold was `-48.98 dBFS` versus a raw-scored local control of `-61.40 dBFS`, so the final hold also failed in the raw domain.
- Telemetry and raw audio now agree that the final hold is not a stable quiet spot.

## Decision
- `tune`

## Conclusion
The raw-capture path was not the blocker anymore once the app relaunched cleanly and the capture window was widened. The current blocker is still controller/authority stability: the raw-scored `180 Hz` candidate and final hold both worsen the tone instead of reducing it.

## Next Step
Use the now-working raw scoring to tighten the controller or authority balance around the `180 Hz` seed, rather than changing the capture plumbing again.

## Notes
The raw-upload recovery proved the capture path can work if the phone app is relaunched cleanly. This rerun checks whether the earlier failure was only a stale app state or whether the controller still collapses on the same candidate.
