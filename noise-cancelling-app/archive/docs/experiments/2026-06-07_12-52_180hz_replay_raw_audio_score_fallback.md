# Experiment: 180 Hz replay raw-audio score fallback

## Status
- `done`
- Start time: 2026-06-07:12-52-00
- End time:   2026-06-07:12-56-00

Approximate time spent on different stages in the experiment, e.g. diagnostics, waiting for phone GUI, etc. as seen in session transcripts.

- phase 1: 4 min 0 s

## Purpose
Keep saved 180 Hz tracker runs useful even when the raw WAV files are gone.

## Hypothesis
If replay falls back to stored raw-audio scores when WAV paths are stale, then the saved hold reports still support raw-audio comparison.

## Control
The current replay path and saved 180 Hz reports stay fixed.

## Variable
Replay now uses stored raw-audio scores when the WAV files are missing.

## Primary Metric
Whether replay can still produce a raw-control versus raw-candidate pair.

## Stop Condition
Stop after one replay pass and one focused regression test pass.

## Setup
- Device(s): none, software-only replay
- Signal type: saved 180 Hz tracker artifacts
- Control path: `scripts/replay_phone_140hz_controller.py`
- Important parameters: `--window-sec 0`, `--raw-window-sec 0.2`
- Source settings: saved `JBL Flip 6` geometry
- Anti-noise settings: saved MacBook anti path
- Commit hash: current working tree before commit
- Hardware check: not required

## Setup Command
None.

## Run Command
`./.venv/bin/python -m pytest tests/test_replay_phone_predictive_controller.py`

## Procedure
1. Add a fallback for stale replay WAV paths.
2. Verify the replay helper still passes existing tests.
3. Replay the saved 180 Hz hold and check for a raw-audio pair.

## Expected Failure Mode
Replay still drops the raw-audio pair when the WAV files are missing.

## Artifacts
- `scripts/replay_phone_140hz_controller.py`
- `tests/test_replay_phone_predictive_controller.py`

## Results
- Focused regression passed.
- Replay completed with a raw capture pair even though the WAV files were missing.
- The replay report fell back to stored score summaries.
- `raw_capture_pairs = 1`
- `raw_capture_identical = true`
- `control_candidate_identical = false`
- `complex_tone_updates = 1`
- `control_law_variants = 10`
- Replay report: `runs/phone_predictive_180hz/20260606-154817_phone_quiet_spot_search/replay_raw_audio_score_fallback/replay_report.json`

## Decision
- `promote`

## Conclusion
Saved tracker reports can still support replay when the raw WAVs are gone.

## Next Step
Use the stored score-summary fallback for future stale replay artifacts.

## Notes
This is a harness resilience change, not a live hardware change.
