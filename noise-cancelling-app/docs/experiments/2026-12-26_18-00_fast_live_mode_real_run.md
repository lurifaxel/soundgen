# Experiment: the fast live mode against main, on real speakers

## Status
- `done`. Run by the thread "Run experiments with both Macs" from 17:36 UTC on 2026-12-26; read afterwards, from
  its saved logs and recordings, by the thread that built the fast mode. The repair is checked in simulation only.

## Run
`benchmark_live.py` at commit b955854: three hums, three runs of each version, Mac volume 55, player 60.
Logs: `runs/benchmark/20261226-173621` in the fast checkout.

## Results, dB(A) quieter (medians)

| Noise | whole sound: main | fast | loudest tone: main | fast |
|---|---|---|---|---|
| fridge | -0.1 | -1.0 | 1.0 | 1.2 |
| freezer | 0.2 | 0.5 | 0.5 | 15.5 |
| transformer | 0.1 | -2.3 | 18.5 | 6.7 |

The loop measured 66 to 90 ms.

## What the logs show
- **Right at first, wrong later.** Before cancelling was first switched off, about 17 s in, the fast version held
  the transformer's 120 Hz some 19-20 dB down, and recordings from that stretch were 10-13 dB quieter below
  200 Hz. Later "on" stretches had it up to 7 dB louder than off, the anti-tone at its limit, or a burst at
  600 Hz until it learned again, after which it was right again. So the delay it believed had gone wrong.
  Probably the timing hiss every 45 s was mistaken for an echo, or the phone lost a piece of sound while
  uploading a recording; the logs did not keep the delay, so which is not known. The limit was a result of
  this, not its cause.
- **The fridge's first run of 340 Hz** was about 12 dB louder from the start above 200 Hz: a test tone read
  wrongly, probably from uneven sound between the two pitches it is measured at.
- **The whole-sound score could not move.** The noise was barely above the room: with cancelling off, the
  transformer read -89 dB and the part above 4 kHz alone -90. Removing everything below 1.5 kHz would have
  given about 0.3 dB (transformer) and 1 dB (fridge). The simulation had no such hiss.

## Repair
- Four very faint tones (1031 to 1829 Hz) keep the timing all the time, in place of the hisses. A large shift
  is believed only when seen twice. Simulated: timing within 0.02 ms, and right again about 2 s after 3 ms of
  sound goes missing.
- A pitch is left alone when its two test tones disagree.
- It learns again when an anti-tone is at its limit without helping.
- `benchmark_live.py` also scores 90-1500 Hz.
- History keeps `moved_ms`, the change of the delay since learning, so the next run can show the cause.

## Next step
A real run with the noise louder (player volume up, so that it is at least 10 dB above the room), when the
Macs are free. Look at the 90-1500 Hz score and at `moved_ms`.
