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

## The fix ran (2026-12-28, 07:52 UTC, `stalls-after-fix-20261228.zip`)
- 274 "stalls" in 72 s, no tone taken. Nothing was dropped, rendering took 0.6 to 2 ms and macOS logged no
  overload: the blocks of 2048 came in pairs (about 90 ms, then 1 ms apart) and the timestamp check took every
  other one for a stall. The three stalls before the fix were real: macOS logged "skipping cycle due to overload".
- The bigger buffer is out of the default again. The check now asks for a shift that lasts (the earliest of the
  last four stamps), and the simulated Mac can give paired blocks. How the real stamps are off is inferred, not
  logged: each run now keeps the first 100 blocks' timing (`blocks` in `report.json`).
- `phone_beside` opens the sound with no block size or latency asked, as always-on does again.

## Next Step
`python scripts/always_on.py --no-camera --seconds 60 --expect 150 --big-buffer`, then the same without the flag.
If the first has no stalls and macOS logs no overload, make the big buffer the default.

## Big buffer against the real stalls (2026-12-28, 08:02 UTC, `buffer-check-20261228-0902.zip`)
- Without `--big-buffer`: 3 stalls, matching 3 overloads in macOS's log. With it: no overload, but 41 false stalls.
  The big buffer does stop the real overloads.
- The recorded timings show why: one block in every 12 or 13 is stamped two blocks (85 ms) early, and the check
  went by the earliest of the last four. Replayed, that check counts 13 stalls in the first 100 blocks.
- Now a stall is a shift that four blocks in a row show: 0 on the recorded timings of both runs, and a lasting
  shift of one block is still counted. How stamps move at a real overload is not recorded, so each stall now logs
  the last 8 blocks' stamps (`stamps_late_ms`). Dropped-audio flags count as before, but none has been seen set.

## Next Step
Both runs again. With `--big-buffer`, no stall entries are expected. Without it, the entries should still match
macOS's overloads; if they do not, the new rule misses real stalls.
