# 0008: Record a session where it touches the hardware

Status: accepted, [first tried on hardware](../experiments/2026-12-24_20-05_first_cancelling_run.md) 2026-12-24. Date: 2026-12-23. Extends [0007](0007-aim-with-the-mac-microphone.md).

## Context

Time with the hardware and a person is scarce. A test run must leave enough behind to find out,
without them, why it did what it did and where the simulator is wrong.

## Decision

- A session reaches the hardware only through `Rig`, and a person only through `ask`. `first_run/`
  records both, without changing the steps in `ear_session.py`.
- Sound is kept raw: the MacBook microphone and both speaker channels for the whole run, and the
  phone's microphone for each reading it takes.
- A replay answers the same calls from the folder. It must play the same commands, which shows
  that nothing the steps depend on is missing.

## Consequences

- A new way for a session to touch the hardware needs a line in `RecordingRig` and `ReplayRig`.
- A replay needs the code that recorded it, or gives differences. The commit is in `session.json`.
- The phone's sound is not continuous. Recording it all would need a change in the phone app.
