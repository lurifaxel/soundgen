# Experiment: JBL Flip 6 fixed candidate playback

## Status
- `failed`
- Start time: 2026-06-06:15-27-00
- End time:   2026-06-06:15-29-00

## Purpose
Play the known good 180 Hz candidate without tracker motion so the room can hear the anti-noise more clearly.

## Hypothesis
If the confirmed fixed candidate is replayed on the current `JBL Flip 6` geometry, then the anti-noise will be easier to hear and the short hold will stay near the earlier successful setting.

## Control
Keep the `JBL Flip 6` / MacBook / phone geometry fixed.

## Variable
Disable tracker motion and replay the fixed 180 Hz candidate.

## Primary Metric
Short hold reduction versus local control.

## Stop Condition
Stop after one bounded playback run.

## Setup
- Device(s): `JBL Flip 6`, MacBook, Android phone
- Signal type: `180 Hz`
- Control path: phone/Mac demo chain
- Source settings: `JBL Flip 6`, `source_amplitude = 0.04`
- Anti-noise settings: `MacBook Pro Speakers`
- Commit hash: `8f112012deaeab593ab72835145b60e47dd614d4`
- Hardware check: verify prep, phone heartbeat, and the speaker chain before the run

## Setup Command
`./.venv/bin/python scripts/run_phone_experiment.py --source-output-device "JBL Flip 6" --anti-output-device "MacBook Pro Speakers" -- ./.venv/bin/python scripts/run_phone_quiet_spot_search.py --source-output-device "JBL Flip 6" --anti-output-device "MacBook Pro Speakers" --source-frequency-hz 180 --source-amplitude 0.04 --search-amplitudes 0.000928 --search-phases-deg 201.983 --confirmation-candidates 1 --confirmation-repeats 1 --final-hold-sec 5`

## Run Command
Pending.

## Results
The shorter playback completed, but it did not produce a stable audible hold.

- `ok = false`
- `best_tone_reduction_db = 0.8834392694253381`
- `final_tone_reduction_db = null`
- `run_dir = runs/phone_quiet_spot_search/20260606-152842_phone_quiet_spot_search`

## Decision
`discard`

## Conclusion
The fixed candidate was audible, but the hold did not stay locked long enough to count as a successful demo.

## Next Step
Shorten the diagnostic to two bursts per device, then rerun if you want another listen test.
