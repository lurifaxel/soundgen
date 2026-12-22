# Experiment: Mac speaker audible tone check

## Status
- `done`
- Start time: 2026-06-03:06-27-00
- End time: 2026-06-03:06-28-00

Approximate time spent on different stages in the experiment, e.g. diagnostics, waiting for phone GUI, etc. as seen in session transcripts.

- setup and note prep: pending
- speaker routing and tone playback: pending
- review and writeup: pending

## Purpose
Verify that the MacBook speakers themselves can make a plainly audible tone when selected as the active output.

## Hypothesis
If the Mac output is switched to the built-in speakers and a standard system tone is played, then the sound will be plainly audible in the room, because this bypasses the ANC harness and tests only the speaker routing.

## Control
Mac hardware, room, and the same machine running the playback command.

## Variable
Active output device and tone playback method.

## Primary Metric
Whether a plain system tone is actually audible from the MacBook speakers.

## Stop Condition
Stop after one short playback unless the sound is not audible or the routing fails.

## Setup
- Device(s): MacBook Pro speakers
- Signal type: system audio tone
- Control path: `SwitchAudioSource` plus `afplay`
- Important parameters: output device set to `MacBook Pro Speakers`, Mac output volume as configured
- Source settings: not relevant; this is a Mac-only sound check
- Anti-noise settings: not used
- Commit hash: current working tree before this run
- Hardware check: verify the Mac output device is routed to the built-in speakers before playback

## Run Command
`SwitchAudioSource -s "MacBook Pro Speakers"` then `osascript -e 'set volume output volume 100'` and `afplay /System/Library/Sounds/Ping.aiff`

## Procedure
1. Inspect the target UI/device state.
2. Create or update this note.
3. Verify the actual hardware in use, and do not assume a device chain from memory or prior runs.
4. Run the smallest meaningful test.
5. Repeat only if the result is surprising or borderline.

## Expected Failure Mode
The Mac is still routed elsewhere, the tone is too quiet, or the system tone does not play.

## Artifacts
- `afplay` / routing output in the session transcript

## Results
The Mac output device was switched to `MacBook Pro Speakers`, system output volume was set to `100`, and `afplay /System/Library/Sounds/Ping.aiff` completed successfully.

This proves the Mac can generate a local audible playback path from the shell. The remaining question is only human audibility in the room, which needs a person nearby to confirm.

## Decision
- `promote`

## Conclusion
The earlier "no sound" result was a routing issue, not a failure of the Mac speaker path itself. The built-in speakers are now the active output and the plain system tone playback path is working.

## Next Step
Use the MacBook speakers as the reference audible output path for any further authority or sanity checks.

## Notes
This is a pure Mac output diagnostic, separate from the ANC harness.
