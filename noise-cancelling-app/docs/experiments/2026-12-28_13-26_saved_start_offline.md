# Experiment: saved startup against a fresh test

## Status
- `done`. 2026-12-28 13:26 UTC.

## Purpose
Check whether the current always-on code starts faster from a kept setting and rejects a stale speaker size.

## Hypothesis
A matching setting reaches 10 dB reduction sooner than a fresh test. A threefold size error triggers a full test.

## Control
One steady 100 Hz hum, with the made-up Mac's speaker delay set to 0.94 s.

## Variable
No setting, matching setting, or a setting with three times the true speaker size.

## Primary Metric
Seconds until the made-up ears first reach 10 dB reduction. Also record 6 dB for comparison.

## Stop Condition
Stop at 40 simulated seconds or after four consecutive steps below -10 dB. A blocking test may overrun the limit.

## Setup
- Offline simulation only, no hardware or audio devices.
- Current code at a9d580de9d3170d85fa0e8980019d0357108eb1e.
- Use the live controller and simulated microphone, speakers, and playback.
- Match the speaker shares to the simulated paths. The saved ear setting uses the existing model guess.

## Setup Command
None. The simulator creates temporary settings.

## Run Command
`./.venv/bin/python -m noise_cancelling.simulate_saved_start`

## Procedure
1. Compare fresh, matching, and stale settings in the same simulated room.
2. Record test decisions, time to threshold, and the final reduction.

## Expected Failure Mode
A stale setting passes the short probe and plays an incorrect command.

## Artifacts
This note and `noise_cancelling/simulate_saved_start.py`. Temporary settings are removed after the run.

## Results
The command above ran twice with identical results before the 6 dB metric was added. The final run gave:

| Case | First 6 dB | First 10 dB | Last ear change | Decision |
| --- | --- | --- | --- | --- |
| Fresh | 27.25 s | Not reached by 40.25 s | -9.85 dB | Full test |
| Matching | 7.85 s | 7.85 s | -42.09 dB at 10.85 s | Short probe |
| Stale size | 16.95 s | 16.95 s | -42.31 dB at 19.95 s | Probe refused, full test |

The fresh case uses the model's default ear guess. The saved cases use the simulated ear setting and the actual speaker shares.
The simulator uses one steady 100 Hz hum and a quieter 49 Hz sound. Ear changes are estimates in the made-up room.
`promote` the saved path for the next hardware comparison.

## Conclusion
A matching setting starts much sooner in this room. The threefold size error triggers the full test.
The fresh guess misses the 10 dB threshold, so the exact speedup depends on the ear setting.

## Next Step
Compare matching and stale settings on the real Mac with the phone beside the head. Measure the time and drop at the phone.
