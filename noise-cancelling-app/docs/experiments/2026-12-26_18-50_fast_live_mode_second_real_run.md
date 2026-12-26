# Experiment: the fast live mode's second real run, on the transformer

## Status
- `done`. Run by the thread "Run experiments with both Macs", 18:44 to 18:48 UTC on 2026-12-26; read afterwards from
  its saved logs by the thread that built the fast mode. The changes that follow are checked in simulation only.

## Run
`benchmark_live.py` at 0088a0f: transformer, two runs each, noise 13.5 dB above the room in 90-1500 Hz, player
28, Mac 55. Logs: `runs/benchmark/20261226-184405` in the fast checkout.

## Results, dB quieter (medians), main / fast
120 Hz tone 15.4 / 0.2; 90-1500 Hz 1.6 / 0.9 dB(A); whole sound -0.2 / 0.9 dB(A).

## What the logs show
- The fast version left 120 Hz alone in both runs: its two test tones, 5 Hz to each side, arrived more than 60
  degrees or 2.5 times apart. Speakers near their low end turn the phase that fast without anything being wrong.
- The delay was followed. It grew in steps of about 4, 8 and 10 ms, 30 to 40 ms in all, and the overtones still
  got 13 to 33 dB quieter after the steps (the program's own readings). Steps that way are gaps in what the Mac
  plays; inferred, as nothing reports them.

## Changes (simulated)
- Four test tones, 4 and 8 Hz to each side. The path at the hum is read from a straight line through them, which
  may be steep; they are refused only when they do not lie near a line. The line's numbers are printed.
- The speakers are opened with 40 ms of delay instead of the shortest, to miss fewer deadlines.
- While a change of delay is being confirmed, the anti-tones are silent.
- Simulated: a speaker 11 ms late at 120 Hz is accepted and cancels as well as a flat one.

## Next step
One hum, about 5 minutes: does 120 Hz pass, how late is it, and do the steps in `moved_ms` stop?
