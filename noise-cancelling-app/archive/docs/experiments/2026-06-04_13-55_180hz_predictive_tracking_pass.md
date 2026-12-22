# Experiment: 180 Hz predictive tracking pass

## Status
- `done`
- Start time: 2026-06-04:13-55-00
- End time: 2026-06-04:14-14-44

## Purpose
Test whether the bounded `180 Hz` predictive tracker can keep the current null from collapsing during a longer hold.

## Hypothesis
If the tracker is updating from phone telemetry in small scheduled steps, then the hold should stay near the trimmed-sweep `180 Hz` result instead of drifting back to control.

## Control
The same JBL Flip 5 source, MacBook Pro Speakers anti-noise path, and phone-measured geometry from the recent hold test.

## Variable
Predictive hold updates during the final window, with a bounded search seed and no broad relock loop.

## Primary Metric
Phone-measured tone reduction at `180 Hz` over the full hold window.

## Stop Condition
Stop after one bounded predictive hold run and inspect the report. If the reduction stays near `5 dB`, the tracking loop is helping; if it still collapses, the current tracker is not enough.

## Setup
- Device(s): Mac server + JBL Flip 5 + Android phone
- Signal type: `180 Hz` tone
- Control path: deterministic phone prep plus phone heartbeat
- Important parameters: `--final-hold-predictive-track`, `--final-hold-relock-rounds 0`, short predictive horizon, narrow `180 Hz` search
- Source settings: `JBL Flip 5` at the current quiet `180 Hz` source amplitude
- Anti-noise settings: `MacBook Pro Speakers`, intentional Mac output volume already set by prep
- Commit hash: current working tree before this run
- Hardware check: confirm `adb`, the Android dev client, the phone heartbeat, and the Mac audio devices before the hold starts

## Setup Command
`./.venv/bin/python scripts/run_phone_predictive_180hz.py --source-output-device "JBL Flip 5" --anti-output-device "MacBook Pro Speakers"`

## Run Command
`./.venv/bin/python scripts/run_phone_predictive_180hz.py --source-output-device "JBL Flip 5" --anti-output-device "MacBook Pro Speakers"`

## Procedure
1. Inspect the target UI/device state.
2. Create or update this note.
3. Run the bounded `180 Hz` predictive tracker once.
4. Inspect the hold segments and final reduction.

## Expected Failure Mode
The null still collapses across the hold window even with predictive tracking.

## Artifacts
- `runs/phone_predictive_180hz/20260604-141236_phone_quiet_spot_search/report.json`
- `runs/phone_predictive_180hz/20260604-141236_phone_quiet_spot_search/config.json`
- `runs/phone_predictive_180hz/20260604-141236_phone_quiet_spot_search/phone_mic_samples.jsonl`

## Results
The bounded `180 Hz` predictive tracker completed the full 30-second hold, and this time it actually updated on every sample (`update_count = 117`, `fallback_count = 0`). The tracker moved the candidate during the window, ending at `180 Hz / 0.013007 / 144.436106°`, but the phone-measured result still collapsed to control: `0.0 dB` RMS reduction, `0.0 dB` tone reduction, and `success_gate.ok = false`.

## Decision
- `stop`

## Conclusion
The predictive loop is now active, but it is not yet steering the system toward a measurable null in this geometry. The problem is no longer “can the loop move?”; it is “can the loop move the right way using the current telemetry and seed?”

## Next Step
Investigate why the `180 Hz` predictive updates do not translate into reduction, likely by revisiting the telemetry weighting, seed quality, or the control metric used for the hold loop.
