# Experiment: Quiet-spot GUI hardware demo

Filename convention: `YYYY-MM-DD_HH-MM_<readable-slug>.md` in UTC, timestamp first.

## Status
- `running`

## Purpose
Verify that the GUI quiet-spot path can actually demonstrate the best proven result on the real JBL Flip 5, MacBook Pro Speakers, and LG H870 Android phone mic setup.

## Hypothesis
If the phone app is on the expected screen and the phone server is running, then the GUI or its replay path can start the proven quiet-spot candidate and show a clear phone-mic dB reduction from the same hardware chain.

## Control
Same JBL source, Mac anti-noise speaker, Android phone mic, adb reverse path, and phone app screen as the proven `140 Hz` run.

## Variable
Use the GUI quiet-spot replay path instead of manually assembling the command line.

## Primary Metric
Whether the GUI path can replay or rerun the quiet-spot candidate and report the measured dB reduction to a human.

## Stop Condition
Stop if the phone server cannot start, the phone app is on the wrong screen, or the replay path fails to run the candidate.

## Setup
- Device(s): JBL Flip 5 source output `3`; MacBook Pro Speakers anti-noise output `2`; LG H870 Android phone feedback mic.
- Signal type: JBL source fixture at `140 Hz`.
- Control path: phone server on `http://127.0.0.1:8765` with `adb reverse tcp:8765 tcp:8765`.
- Important parameters: `140 Hz` preset, `6 dB` success threshold, `10 s` required duration, replay-best-candidate path.
- Source settings: JBL output device `3`; generated source amplitude `0.16`; source frequency `140 Hz`.
- Anti-noise settings: MacBook Pro Speakers output device `2`; Mac system volume should be high enough for the known-good quiet spot.
- Commit hash: `ec613fa`.
- Hardware check: phone app foreground should be `com.anonymous.phonenoisesource/.MainActivity`.

## Run Command
Use the GUI quiet-spot demo or replay-best-candidate path after starting the local phone server.

## Procedure
1. Inspect the current phone screen and server state.
2. Create or update this note.
3. Start the local phone server.
4. Use the GUI quiet-spot replay path or equivalent script path.
5. Record the run directory and the measured reduction.

## Expected Failure Mode
The GUI path is wired but the runtime phone server or app state prevents the run from actually starting.

## Artifacts
- `runs/phone_quiet_spot_search/.../config.json`
- `runs/phone_quiet_spot_search/.../phone_mic_samples.jsonl`
- `runs/phone_quiet_spot_search/.../report.json`

## Results
- Android dev-client rebuild and reinstall completed successfully on the connected LG H870.
- The phone app opened on `com.anonymous.phonenoisesource/.MainActivity`.
- The phone heartbeat endpoint now reports `screen: phone-noise-source`, `connection_state: connected`, `audio_primed: true`, and an active mic meter.
- The visible phone screen shows `Connected | Idle` and the correct `http://127.0.0.1:8765` server URL.
- The Play Protect install prompt briefly interrupted the reinstall and had to be dismissed on the phone before the app could launch.
- The quiet-spot GUI preset now warns explicitly when the JBL Flip 5 is not visible to macOS, instead of failing with an empty source selection.
- macOS audio device enumeration currently shows only the built-in MacBook devices and virtual adapters; the JBL Flip 5 is not present in the Mac audio device list right now.
- The JBL Flip 5 was later reconnected and appeared as a Bluetooth-connected output device in macOS audio.
- The GUI replay path started successfully with the JBL Flip 5 source and MacBook Pro Speakers anti-noise pair.
- The fresh replay run wrote `runs/phone_quiet_spot_search/20260528-162928_phone_quiet_spot_search/report.json`.
- The fresh replay run did not reproduce a quiet spot: the final report shows `reduction_db = -23.09 dB`, meaning the anti-noise candidate was louder than the control baseline on this pass.
- The replay used the previously saved winner from the earlier geometry, not a fresh search.
- Because the Mac, JBL Flip 5, and phone had moved, the old `140 Hz / 0.105 / 22.5°` candidate no longer lined up with the current secondary path.
- The GUI now checks the current quiet-spot geometry against the saved report before replaying; if the source/anti device pair or source settings changed, it falls back to a fresh search instead of reusing the stale candidate.
- The phone app later showed a redbox when the mic stream was started automatically during startup; the app now launches cleanly again with the mic meter held back until explicitly enabled for diagnostics.

## Decision
- `repeat`

## Conclusion
- The GUI demo path is now operational again, and the phone-side prerequisites can be brought back to ready state.
- The currently replayed `140 Hz` candidate is not a valid human-demo win under the present conditions, so it should not be treated as the proven result.
- The old quiet-spot result is geometry-dependent and should be treated as tied to the earlier placement, not as a reusable answer after movement.
- The replay path now encodes that lesson: it refuses to reuse stale geometry automatically.
- The phone app startup path is stable again, but the mic meter should be treated as opt-in until we revalidate the stream path on this device/build.

## Next Step
Rerun or refresh the quiet-spot search from the GUI to look for a better candidate under the current geometry, or re-examine the earlier positive report if the baseline has drifted.

## Notes
This is the real hardware verification for the GUI milestone.
