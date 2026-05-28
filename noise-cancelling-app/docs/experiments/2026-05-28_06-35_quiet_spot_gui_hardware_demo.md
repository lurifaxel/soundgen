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

## Decision
- `repeat`

## Conclusion

## Next Step
Reconnect or reselect the JBL Flip 5 so it appears in the Mac audio device list, then rerun the quiet-spot demo and capture the resulting report.

## Notes
This is the real hardware verification for the GUI milestone.
