# Current Understanding: phone source probe raw capture timing

## Snapshot
- Status: `concluded`
- Last updated: `2026-06-29 06:24 UTC`
- Scope: what the JBL Flip 5 source-probe run established about raw capture timing, artifact resolution, and stale server state.

## What We Know
- The latest JBL 1000 Hz sanity check did not produce usable raw scores.
- The report failed with `raw_tone_delta_missing` and `visibility_failed`.
- The report was written before the ambient raw WAV landed on disk.
- The ambient raw WAV and JSON eventually appeared under the reused phone-server run dir.
- The source raw WAV and JSON never appeared anywhere under `runs/`.
- The report resolved artifacts from `runs/lg_pcm_reprep/20260618-082656_phone_testbed_setup`.
- That path came from the phone server state, not from the per-run sanity-check directory.
- The phone server log shows the raw-upload endpoint was reached.
- The source-capture command was issued, but no source artifact was found afterward.
- The harness now waits for the actual WAV and JSON files before scoring.
- Raw-capture reports now record whether the path came from the heartbeat or from derived server state.

## What Seems Non-Viable
- Trusting the report immediately after the raw-capture command returns.
- Treating `wait_for_raw_capture_upload(..., timeout_sec=20)` as enough for this phone path.
- Using server-state `run_dir_path` as proof that the current run produced the artifacts.
- Interpreting `raw_tone_delta_missing` as evidence that the audio path is dead.

## What Still Looks Plausible
- The ambient capture path works, but uploads can land after the report is written.
- The source capture path may be slower, dropped, or otherwise failing independently.
- The run dir may be stale or reused, which makes artifact resolution confusing.
- A longer wait, or a file-existence check, may make the run reliable enough to score.

## Current Constraint
- The harness can declare failure before the raw artifact exists.
- That makes it hard to distinguish a real audio-path failure from a timing failure.

## Algorithm Overview
- Arm the phone mic meter with a raw-capture request.
- Wait for the heartbeat to show the capture.
- Build the artifact path from the phone server `run_dir_path`.
- Score the WAV if it exists, then compute source-minus-ambient deltas.

## Domain Terms
- `raw capture`: a short WAV and JSON upload from the phone mic.
- `heartbeat`: the phone status polled by the Mac harness.
- `run_dir_path`: the directory the phone server says it is writing into.
- `tone delta`: target-frequency energy difference between source and ambient windows.
- `visibility`: a gate that decides whether the source tone is strong enough to trust.

## Most Useful Next Experiments
- Rerun the same probe with a longer raw-capture wait.
- Add a file-existence check before scoring.
- Force a fresh phone-server run dir, then repeat the same probe once.
- Inspect the source-capture heartbeat details if the WAV still never appears.

## What To Change
- Make raw scoring wait for the WAV and JSON to exist, not just the heartbeat flag.
- Distinguish stale server state from the actual capture output path in the report.
- Surface raw-capture timeout versus upload failure as separate outcomes.
- Log the actual file existence check in the report.

## What Not To Spend Time On
- Further ANC tuning until raw capture completion is trustworthy.
- Interpreting a single missing artifact as proof that the speaker path is dead.
- Comparing source candidates before the capture pipeline is stable.

## Evidence Links
- [2026-06-26_18-08_jbl_flip5_1000hz_source_sanity_check.md](/Users/axel/Dev/soundgen/noise-cancelling-app/docs/experiments/2026-06-26_18-08_jbl_flip5_1000hz_source_sanity_check.md)
- [phone_speaker_sanity_check report](/Users/axel/Dev/soundgen/noise-cancelling-app/runs/phone_speaker_sanity_check/20260626-195107_phone_speaker_sanity_check/report.json)
- [phone testbed setup report](/Users/axel/Dev/soundgen/noise-cancelling-app/runs/lg_pcm_reprep/20260618-082656_phone_testbed_setup/setup_report.json)
- [phone server log](/Users/axel/Dev/soundgen/noise-cancelling-app/runs/lg_pcm_reprep/20260618-082656_phone_testbed_setup/phone_server.log)
- [phone command log](/Users/axel/Dev/soundgen/noise-cancelling-app/runs/lg_pcm_reprep/20260618-082656_phone_testbed_setup/phone_command_log.jsonl)

## Notes
- This snapshot is about harness truth, not algorithm quality.
- The harness fix is in place.
- The remaining question is runtime validation on the connected hardware.
