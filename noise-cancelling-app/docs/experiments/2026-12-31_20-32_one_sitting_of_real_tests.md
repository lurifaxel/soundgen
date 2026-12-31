# Experiment: the one sitting of real tests

## Status
- `done` for the part that needs nobody; the part that needs ears: waiting
- Start time: 2026-12-31:20-32 UTC

## Purpose
The checks in [real-tests.md](../real-tests.md), at a new spot.

## Setup
MacBookPro18,3 cancelling (volume 70), the other Mac playing, the Pixel on the hosted page where an ear would be.
Commit `907fa18`. Command: `RealTests.command`, started by axel. Then, with the phone in place, a rerun of the hum
comparison, kept tone and new tone (a script calling the same functions; the phone-beside setting was kept for
kept tone and set aside before new tone, then put back for the ears part).

## Results

| Check | First run | Rerun |
| --- | --- | --- |
| hum | `without` 5.7 dB, `with` -4.0 dB, one check each; `with` stalled before and after its check | no check: both ways stalled first |
| new tone | FAIL: stalled, widened the buffer, delay 0.26 s | FAIL: the same, delay 0.17 s |
| phone beside | PASS: 9.0 dB quieter at the phone (8.9, 9.1), with stalls | not rerun |
| kept tone | FAIL: stalled, widened | FAIL: the same |
| mac app | FAIL: "the Mac's sound does not run at 48 kHz" | not rerun |
| phone page | PASS: hosted page connected; 964 damaged stretches, 1061 after the reruns | |

**The stalls.** 8 of this day's 11 recorded runs (this Mac, both kinds) had at least one. In the logged always-on
ones the callbacks came on time (about one block apart), rendering took under 1 ms and no drop flag was set, while
both stream time stamps stepped by 12 to 20 ms. They did not line up with the app build, which ended before the
first sound. Load average 2 to 4. The cause is not known. An earlier [lesson](lessons.md) is that a stall leaves the
delay longer for good, so the check should not be relaxed before the delay is measured across one.

## Afterwards (20:57 to 21:18 UTC)
- `stall_probe.py`, silent, twice (second while logs were being read): 0 stalls in all four ways.
- `stall_probe.py --tone 173` at `ec3029f`: idle 0 stalls with both buffers; busy, the small buffer stalled 32 times
  (15 blocks of lost sound, "input overflow", 12 ms stamp jumps, delay unchanged, heard tone's phase stepping by 8 to
  155 degrees), the large buffer 0. Tonight's earlier stalls set no lost-sound flag, so they may be another fault.
- 28 December, same Mac: 9 of 50 always-on reports had stalls (109 in all), so the fault is not new.
- Mac app, 120 Hz from the other Mac, `--unattended 60`: PASS, delay 0.073 s. Rates were already 48 kHz, so the 44.1
  kHz fix (PR 478) was not exercised.
- The part that needs ears had not been started at 21:18 UTC.

## Unattended rerun with the large buffer (21:27 to 21:35 UTC, on battery)

| Check | Commit, command | Result |
| --- | --- | --- |
| new tone | `35b0974`, `always_on.py --no-camera --expect 150 --seconds 90 --big-buffer`, kept settings set aside | `RESULT: PASS: 150.0 Hz played from 13 s`, sound delay 0.94 s, no stall |
| hum, without | `35b0974`, `compare_following.py` (no large-buffer option) | 5.4 dB (5.8 steady), 1 check, after 1 stall; 120 Hz 9.7, 102 Hz 3.3, 153 Hz -0.8 |
| hum, with | the same | no check: gave up after 5 stalls in a short while; delay taken 38 ms |
| kept tone | `97f187a`, `--expect 150 --seconds 45 --big-buffer`, the phone-beside setting | `RESULT: PASS: 150.0 Hz played from 6 s`, sound delay 0.94 s, no stall |

How much quieter the tones got was not measured in new tone and kept tone. New tone saved no setting. Two earlier
tries of kept tone ended at once and count for nothing: the script that started them closed standard input, which
stops `always_on.py`. Phone page: connected afterwards; 1718 damaged stretches after the hum comparison.

So always-on got through with the large buffer, and the ear mode, still on the small one, stalled as before.

**Following against without** is not settled: the only `with` figure comes from a run with stalls.

**The app.** The built-in microphone read 44.1 kHz before the run. Unproven guess: setting 48 kHz on the joined
device alone does not move its parts (`mac/Sources/CAudio/coreaudio.c`).

## Artifacts
- `runs/real-tests/20261231-222714-rerun2/`, `-223422-rerun5/`
- `runs/real-tests/20261231-213229/`, `runs/real-tests/20261231-214439-rerun/`
- `runs/always-on/`, `runs/live-ears/` from 20261231-2033 to -2050 (local time)

## Next Step
1. Give the ear mode (`live_cancel.py`) the large buffer and rerun the hum comparison: following against without
   is still not settled.
2. Find what differs between the idle probe with a tone (no stalls) and the recorded runs.
3. Start the app and check the 48 kHz fix with the microphone set to 44.1 kHz first.
