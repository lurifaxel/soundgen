# Current Understanding: Wi-Fi, and 100 Hz at one spot

## Snapshot
- Status: `active`
- Last updated: `2026-12-26 10:35 UTC`
- Scope: steady tones with the MacBook speakers. Replaces `2026-12-24_20-55_current_understanding_cancelling_at_the_ears.md`.

## What We Know
- Measured: the phone works as the microphone over Wi-Fi, in its browser, nothing to install. At one still
  spot, Mac's own tone: 22.5 dB at 200 Hz (24.7 over USB the day before), 16.9 dB at 100 Hz. One run each.
- Measured: a 100 Hz tone from another source, one spot: 15.8 dB with the volume set to 60, 16.0 dB with the
  app raising it itself from 40 to 53. At 40 the run stopped: the speakers only about matched the noise.
- Measured: the phone's browser records about 20 dB quieter than the native app (Android, Firefox).
- Measured, over USB: 6 dB or more at both ears on an outside 400 Hz tone, once (11.3 and 9.9 dB,
  `2026-12-25_11-09_both_ears_pass_and_listening.md`). Its blind listening test got no answers.
- Simulated: at 100 Hz sitting close is worth more than any software change.

## What Seems Non-Viable
- The room's own sound at axel's as a test hum: its one steady tone is about 1% of what is heard.
- Volume fixed at 40 for low pitches with the Mac's speakers.

## What Still Looks Plausible
- A real 100 to 200 Hz hum, from a fridge, a transformer or a recording played on the JBL speaker.
- Both ears at 100 Hz, sitting close (simulated 75% up close; not tried).

## Current Constraint
No real hum at hand, and no person has yet said the noise sounds quieter.

## Algorithm Overview
The phone measures how the noise and each speaker sound where it is, against the Mac microphone, on its own
clock, so network delay does not matter. The Mac microphone alone then follows the noise and corrects the tone.
The run starts at volume 40 and turns up, at most to 75, when the speakers reach less than 1.5 times the noise.

## Domain Terms
- Reach: how strong the speakers can be at the phone, compared with the noise there.
- Hold: a few seconds with the phone still, measuring.
- dB: how much quieter; 10 dB sounds about half as loud.

## Most Useful Next Experiments
1. A hum played on the JBL speaker across the room, one spot.
2. Both ears over Wi-Fi at 100 Hz, sitting close.
3. The blind listening test, answered.

## What To Change
Nothing until the next run says what limits it.

## What Not To Spend Time On
Comparing Wi-Fi with USB further.

## Evidence Links
The `2026-12-26_*` notes here, `2026-12-25_11-09_...` and `2026-12-25_14-20_why_hum_runs_fail...`.
