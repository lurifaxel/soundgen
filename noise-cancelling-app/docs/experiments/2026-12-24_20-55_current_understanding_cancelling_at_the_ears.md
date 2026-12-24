# Current Understanding: cancelling at the ears

## Snapshot
- Status: `active`
- Last updated: `2026-12-24 20:55 UTC`
- Scope: steady tones, cancelled at both ears with the MacBook speakers, after the first runs on hardware.

## What We Know
- Measured: an 800 Hz tone the Mac played itself dropped 12.8 dB at the left ear and 16.7 dB at the
  right, one run, head still ([note](2026-12-24_20-05_first_cancelling_run.md)).
- Measured: the delay from speakers to microphone is 170 to 190 ms, which the follower can wait for, but
  a stall lengthens it for good ([note](2026-12-24_19-10_delay_and_stalls.md)).
- Measured: the phone's gain held relative to the Mac's; the speakers hold back by about 1 dB when loud
  ([note](2026-12-24_09-45_quiet_room_test.md)).
- Simulated only: reductions for a noise from across the room, and following a moving head.

## What Seems Non-Viable
- The `low` latency setting: it stalled.
- A 100 Hz hum at about -86 dBFS as a test noise: too faint.

## What Still Looks Plausible
- Cancelling a steady hum from a fan or similar in the room. Not tried at the ears on hardware.
- Re-aiming from the camera as the head moves. Simulated only.

## Current Constraint
No clear steady noise in the room that the Mac does not play itself.

## Algorithm Overview
The phone visits each ear and measures how the noise and each speaker sound there, compared with the Mac
microphone. The phone is then put down, and the Mac microphone alone follows the noise and corrects a
tone from each speaker.

## Domain Terms
- Anti-tone: the tone played to cancel the noise.
- dB: how much quieter; 10 dB sounds about half as loud.
- Spill: what one anti-tone adds at another tone's pitch, a sign of distortion.

## Most Useful Next Experiments
1. A steady hum from a fan, same run.
2. Two tones, to try the distortion test on hardware.
3. The ruler check for the camera, in its present form.

## What To Change
Nothing until the next run says what limits it.

## What Not To Spend Time On
Making the delay shorter: it does not limit steady tones.

## Evidence Links
The notes linked above.
