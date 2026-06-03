# Experiment: 140 Hz path calibration seeded vs unseeded

## Status
- `done`
- Start time: 2026-06-03:12-06-00
- End time:   2026-06-03:12-11-00

Approximate time spent on different stages in the experiment, e.g. diagnostics, waiting for phone GUI, etc. as seen in session transcripts.

- setup and note prep: 4 min
- calibration / authority check: pending
- seeded vs unseeded comparison: pending

## Purpose
Check whether a short `140 Hz` calibration step can estimate the Mac-to-phone path well enough to seed a better anti-tone than an uncalibrated guess.

## Hypothesis
If we measure the `140 Hz` source/anti response on the current JBL / Mac / Android setup and use that path information to seed the quiet-spot search, then the seeded candidate will beat the uncalibrated start because the controller begins closer to the current acoustic path.

## Control
Current hardware geometry, phone app/server path, and the same `140 Hz` target frequency.

## Variable
Use the calibration-derived seed versus a run with no calibration seed.

## Primary Metric
Phone-measured `140 Hz` tone reduction at the best candidate and in the short hold, comparing seeded versus unseeded runs.

## Stop Condition
Stop after one short calibration pass and one short seeded/unseeded comparison that are directly comparable.

## Setup
- Device(s): JBL Flip 5 source, MacBook Pro Speakers anti-noise, LG H870 Android phone mic
- Signal type: `140 Hz` tone
- Control path: phone heartbeat over `http://127.0.0.1:8765`, with `adb reverse` for the phone app and Metro
- Important parameters: current live geometry, calibration seed, short comparison runs, phone telemetry
- Source settings: JBL source device `3`, source amplitude to be determined by the comparison run
- Anti-noise settings: MacBook Pro Speakers output device `2`, anti amplitude/phase chosen by the seeded search
- Commit hash: current working tree before the run
- Hardware check: verify the phone heartbeat is connected, the phone app is on `phone-noise-source`, the Mac output is on `MacBook Pro Speakers`, and the JBL is available before running

## Setup Command
`./.venv/bin/python scripts/prepare_phone_testbed.py`

## Run Command
Calibration/authority pass:
`./.venv/bin/python scripts/run_phone_source_authority.py --source-output-device 3 --anti-output-device 2 --server-url http://127.0.0.1:8765 --frequencies-hz 140 --source-amplitude 1.0 --anti-amplitudes 0.03,0.06,0.09`

Seeded quiet-spot comparison:
`./.venv/bin/python scripts/run_phone_quiet_spot_search.py --source-output-device 3 --anti-output-device 2 --server-url http://127.0.0.1:8765 --source-frequency-hz 140 --source-amplitude 0.16 --search-frequencies-hz 140 --search-mode spsa --secondary-path-ir runs/20260528-200942/secondary_path_ir.npy --secondary-path-report runs/20260528-200942/secondary_path_report.json --confirmation-candidates 3 --confirmation-repeats 2 --confirmation-score-sec 1.0 --final-hold-sec 2 --final-hold-segment-sec 2 --final-hold-relock-rounds 0 --final-hold-freeze-phase --interleave-control --target-reduction-db 3 --required-success-sec 2`

Unseeded quiet-spot comparison:
`./.venv/bin/python scripts/run_phone_quiet_spot_search.py --source-output-device 3 --anti-output-device 2 --server-url http://127.0.0.1:8765 --source-frequency-hz 140 --source-amplitude 0.16 --search-frequencies-hz 140 --search-mode spsa --confirmation-candidates 3 --confirmation-repeats 2 --confirmation-score-sec 1.0 --final-hold-sec 2 --final-hold-segment-sec 2 --final-hold-relock-rounds 0 --final-hold-freeze-phase --interleave-control --target-reduction-db 3 --required-success-sec 2`

## Procedure
1. Inspect the target UI/device state.
2. Create or update this note.
3. Verify the actual hardware in use, and do not assume a device chain from memory or prior runs.
4. Run the smallest meaningful test.
5. Compare the seeded result against the unseeded guess.

## Expected Failure Mode
The calibration seed does not materially improve the best candidate, which would imply the path estimate is too weak or too stale to justify the predictive seed.

## Artifacts
- `runs/phone_source_authority/.../config.json`
- `runs/phone_source_authority/.../phone_mic_samples.jsonl`
- `runs/phone_source_authority/.../report.json`
- `runs/phone_quiet_spot_search/.../config.json`
- `runs/phone_quiet_spot_search/.../phone_mic_samples.jsonl`
- `runs/phone_quiet_spot_search/.../report.json`

## Results

The deterministic prep passed after loosening the phone-foreground check to accept the app's focused activity when the phone heartbeat was already healthy.

Calibration / authority pass:
- `140 Hz` source at the phone mic: `-44.52 dBFS`
- best Mac anti-only at the phone mic: `-24.59 dBFS`
- anti vs source: `+19.92 dB`
- `all_have_authority=true`

Seeded quiet-spot comparison:
- Seed candidate from the existing calibration artifact: `140 Hz / 0.09 / 281.85°`
- Best evaluated candidate: `140 Hz / 0.093125 / 264.0375°`
- Best evaluated reduction: `9.90 dB` RMS versus local source-only control
- Best evaluated tone reduction: `0.34 dB`
- Confirmation mean reduction: `14.84 dB` RMS over 2 repeats
- Confirmation mean tone reduction: `-1.28 dB`
- Final 2-second hold reduction: `4.49 dB` RMS
- Final 2-second hold tone reduction: `-0.04 dB`

Unseeded quiet-spot comparison:
- Best evaluated candidate: `140 Hz / 0.005 / 7.5°`
- Best evaluated reduction: `6.31 dB` RMS versus local source-only control
- Best evaluated tone reduction: `0.20 dB`
- Confirmation mean reduction: `1.52 dB` RMS over 2 repeats
- Confirmation mean tone reduction: `0.087 dB`
- Final 2-second hold reduction: `0.29 dB` RMS
- Final 2-second hold tone reduction: `-0.03 dB`

Comparison:
- The seeded run found a stronger short-lived RMS candidate and a stronger final-hold RMS reduction.
- The unseeded run had slightly cleaner tone reduction in confirmation, but neither run produced a clearly positive tone-reduction hold.
- On the tone metric that matters for a predictive anti-tone, the calibration seed was not a convincing win.

## Decision
- `tune`

## Conclusion
- The existing calibration artifact is still useful as a search aid, but it is not yet a stable predictive seed for the current `140 Hz` path on this geometry.
- The seed helped the RMS search surface more than it helped the tone-specific hold.
- The current path is therefore not yet good enough to claim the seeded candidate is better than an uncalibrated guess in the sense the goal wanted.

## Next Step
- If we continue this goal, the next step should be a more direct phone-side path estimate or a different seed construction, not just reusing the same old calibration artifact.

## Notes
Keep the run short; the goal was to test whether calibration produces a better starting point, not to fully solve long-hold stability yet.
