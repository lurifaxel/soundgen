# Experiment: new geometry authority check

## Status
- `done`
- Start time: 2026-06-03:06-20-00
- End time: 2026-06-03:06-23-00

Approximate time spent on different stages in the experiment, e.g. diagnostics, waiting for phone GUI, etc. as seen in session transcripts.

- setup and note prep: pending
- authority sweep: pending
- review and writeup: pending

## Purpose
Measure how much source-vs-anti headroom the new 5 m geometry leaves at the phone mic before attempting any quiet-spot search.

## Hypothesis
If the source is now 5 m away and the noise is more realistic, then the MacBook anti-noise path may have a clearer chance to compete at the phone mic, especially around `140 Hz`, because the source may be less overwhelming than in the old close-in setup.

## Control
The phone placement, MacBook placement, phone app/server path, and measurement method stay the same. Only the source geometry changes to the new 5 m placement.

## Variable
Source distance / geometry relative to the MacBook and phone.

## Primary Metric
`anti_vs_source_db` at `80`, `140`, and `200 Hz`, plus the `all_have_authority` flag.

## Stop Condition
Stop after the authority sweep. If the MacBook anti-noise path is still more than about `6 dB` below the source at `140 Hz`, do not start a quiet-spot search on this geometry yet.

## Setup
- Device(s): JBL Flip 5 source, MacBook Pro speakers anti-noise, Android LG phone feedback mic
- Signal type: sine tones at `80`, `140`, `200 Hz`
- Control path: phone app connected over `adb reverse` to `http://127.0.0.1:8765`
- Important parameters: default source amplitude `0.16`, default anti amplitudes from the authority sweep script
- Source settings: JBL Flip 5 is now about `5 m` away from the MacBook and phone
- Anti-noise settings: MacBook Pro Speakers output device `2`
- Commit hash: current working tree before this run
- Hardware check: verify the Mac audio output devices and phone heartbeat before trusting any measured result

## Run Command
`./.venv/bin/python scripts/run_phone_source_authority.py --source-output-device 3 --anti-output-device 2 --server-url http://127.0.0.1:8765`

## Procedure
1. Inspect the target UI/device state.
2. Create or update this note.
3. Verify the actual hardware in use, and do not assume a device chain from memory or prior runs.
4. Run the smallest meaningful test.
5. Repeat only if the result is surprising or borderline.

## Expected Failure Mode
The 5 m source is still too weak or too messy for the MacBook anti-noise path to compete at the phone mic, especially at `80 Hz` or even `140 Hz`.

## Artifacts
- `runs/phone_source_authority/.../config.json`
- `runs/phone_source_authority/.../phone_mic_samples.jsonl`
- `runs/phone_source_authority/.../report.json`

## Results
The new 5 m geometry did not restore anti-noise authority at the phone mic.

Key values from `runs/phone_source_authority/20260603-062259_phone_source_authority/report.json`:
- `80 Hz`: source `-28.8 dBFS`, best Mac anti `-44.2 dBFS`, `anti_vs_source_db=-15.4 dB`, authority `false`
- `140 Hz`: source `-39.8 dBFS`, best Mac anti `-57.1 dBFS`, `anti_vs_source_db=-17.3 dB`, authority `false`
- `200 Hz`: source `-53.5 dBFS`, best Mac anti `-61.7 dBFS`, `anti_vs_source_db=-8.2 dB`, authority `false`
- Overall: `all_have_authority=false`

## Decision
- `discard`

## Conclusion
Moving the source farther away made the source itself weaker at the phone, but it did not make the Mac anti-noise competitive enough to support a quiet-spot search. The new geometry is still not viable for the current MacBook-speaker anti-noise path.

## Next Step
Treat the 5 m layout as a negative authority result. If we continue, the next meaningful step is a different source or anti-noise placement, not a quiet-spot search on this exact geometry.

## Notes
This is a geometry diagnostic, not a cancellation attempt.
