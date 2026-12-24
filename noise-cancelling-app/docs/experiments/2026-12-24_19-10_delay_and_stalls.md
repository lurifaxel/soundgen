# Experiment: the delay from speakers to microphone on the real Mac

## Status
- `done`. Measured on the MacBook.
- Start time: about 2026-12-24:19-15 UTC (delay); about 19-30 UTC (stall counting)
- End time:   about 2026-12-24:19-25 UTC; about 19-40 UTC

Written after the measurements. Times are approximate.

## Purpose
The first real quiet test reported 192 ms, called it too slow, and found the delay 30 ms longer at
the end.

## Hypothesis
The jump in the quiet test came from a stall of the audio stream, and stalls can be told from flags or
timestamps.

## Control
The same Mac, speakers, volume 100 and sweep.

## Variable
The sound system's latency setting.

## Primary Metric
Changes of the delay by more than 1 sample.

## Stop Condition
3 minutes per setting; 5 and 3 minutes for stall counting.

## Setup
- Device(s): MacBook speakers and microphone only.
- Signal type: the quiet test's short sweeps, left speaker, one every 2 s.
- Commit hash: `11a1dbc` for the delay, `1581f8b` for stall counting.
- Run command: a throwaway script, not kept, so these runs cannot be repeated exactly.

## Expected Failure Mode
No jump happens, and the cause stays unknown.

## Artifacts
None kept: the sweeps' recordings were not saved.

## Method
The saved audio of that session, and short sweeps every 2 s from the left speaker for 3 minutes each
with the sound system's default latency and with `latency="low"`. Nothing played in response to the
microphone. The sweep script was not kept.

## Results

| Stream | Delay | Change in 3 minutes |
| --- | --- | --- |
| quiet test (default) | 192 ms | +1426 samples (30 ms), between the left ear and right ear parts |
| default | 171 ms | under 0.02 samples |
| `latency="low"` | 114 ms | +1950 samples (41 ms) at one stall, and it stayed |

The stall in the low-latency run came with "input overflow" flags and a 70 ms jump in the stream's
timestamps. The quiet test's jump came with no flag. Its timestamps were not recorded, so that it
was a stall too is a guess.

### Stall counting, on the same Mac
The same sweeps with the code that counts stalls (PR 55):

| Stream | Time | Stalls counted | Delay changes over 1 sample | Status flags |
| --- | --- | --- | --- | --- |
| default | 5 min | 0 | none | none |
| `latency="low"` | 3 min | 2, 0.4 s apart | one, +2034 samples (42 ms) | 2 "input overflow" |

The two counts were one stall: a 64 ms timestamp jump, then a second overflow with no jump. Away from
it the timestamps strayed by at most 0.03 ms, far under the 10 ms that counts as a stall. There was no
false alarm. No stall came without a flag, so the timestamp check alone is still untried on hardware.

## Decision
- `promote`: keep the default latency. Notice stalls by flags and timestamps, and stop cancelling.
- The delay limit of 120 ms was from when the follower waited 0.1 s. It waits 0.3 s now.

## Conclusion
A delay of up to about a quarter second only slows the follower, which follows steady tones. A delay
that changes does matter: the measured speaker paths no longer hold.

## Next Step
See how often stalls happen during real runs. The first cancelling run had none.
