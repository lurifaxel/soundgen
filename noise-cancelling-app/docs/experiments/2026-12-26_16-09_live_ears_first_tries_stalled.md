# First tries of live mode with ears: the Mac's sound stalled

Written afterwards, from the events of `runs/live-ears/20261226-160911-672444` and `20261226-160938-116384`.

## Status
- `done`. Run by the "Run experiments with both Macs" thread: `live_cancel.py --ears --unattended 180 --volume 55
  --max-tones 1`, 150 Hz from the other Mac, at commit `b3d1285`. No camera (unattended never opens it).

## Results
No gain was measured. Both runs stopped on one stall each: the first about 11 s into the run, during the first
ear hold; the second about 33 s in, on the first correction at the ears. Each was a jump in the stream's
timestamps (`audio_slip`); the sound system reported no lost audio. The cause is not known.

## Decision
`tune`

## Conclusion
One stall must not end a session. It now falls silent, plays the speaker test again, turns the measured paths by
what changed, and carries on (tested in the made-up room only). Camera faces are now looked for at most 12 times a
second; what that saves on the Mac is not measured.

## Next Step
The same command again.

## Second round, 16:24 UTC (`runs/live-ears/20261226-162423-561321`, commit `8634d64`)
- At the phone's spot, 150 Hz: 11.5 dB (check called left) and 13.4 dB (right) about 10 s after reaching the
  ears. No 180 s figure: stopped after 5 stalls in about 100 s. The mending worked four times; each time the
  speaker paths had turned by a large angle, so the stalls were real.
- The stalls came about 1 s after following began, not during the checks' own following, which does not work
  out the aim. Working out the aim took 16 ms of pure Python each correction (replayed from this run): both
  "ears" were the same spot, so two speakers could not tell them apart. That also drove one speaker to its
  limit, the likely reason for the low figures. A guess, not proven: the sound callback waited for Python.
- Changed: the aim is worked out only when it can change, threads take turns every 0.5 ms, unattended aims as
  one ear, no sound is recorded, no web page without a camera, the volume is asked every 10 s.

## Third round, 16:36 UTC (`runs/live-ears/20261226-163612-307885`, commit `269cfa2`, after PR 181)
- No stalls in the whole run, although a VS Code helper was using 78% of a processor just before it.
- All checks at the phone's one spot, aimed as one ear. About 10 s after reaching the ears: 17.6 and 17.7 dB.
  After 180 s with only the Mac's microphone following: 15.6 dB, and 40.1 dB a few seconds later.
- Two checks of one spot 25 dB apart: a single check says little. The hold test had 25 dB at 3 min.
