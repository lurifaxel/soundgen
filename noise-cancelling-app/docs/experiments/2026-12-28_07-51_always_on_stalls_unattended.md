# Experiment: why always-on stalled in the first unattended runs

## Status
- Written from the saved runs (`stalls-20261228-0738.zip`); the fix has not run on a Mac.

## Purpose
Both unattended runs of 2026-12-28 (07:38 and 07:41 UTC) had 2 and 3 stalls; `phone_beside.py` right after had none.

## Method
The three runs' reports, and the code of the two programs.

## Results
- Always-on already opened its stream with `open_duplex` (no low latency, 0.5 ms thread switch).
- The stalls fell during plain cancelling: no speaker test, key press or phone recording is tied to them. The run
  without a phone stalled too.
- The reports did not say what a stall looked like, so the cause is not known. `phone_beside` cancelled for under a
  minute, too short to show it is free of them.
- Earlier always-on runs of about 500 s had none. Since then came the thread switch setting and the sliders' tenth
  of a second loop, and this morning other apps were busy on the Mac. None is shown to be the cause.
- The 3.0 dB at the phone against 10.2 dB was not the stalls: none fell near the measurement. Always-on plays its
  desk guess for ears; `phone_beside` measures the spot where the phone is.

## Changes
- Always-on asks for blocks of 2048 samples and 0.25 s latency each way, more slack for a late callback. The
  speaker test waits longer to match.
- A stall is logged with what was dropped, the time since the last callback and the time spent rendering.

## Limits
Nothing here can reproduce Core Audio.

## Decision
`repeat`

## Next Step
The same two unattended runs. If it still stalls, the `slip` entries say whether the callback was late.
