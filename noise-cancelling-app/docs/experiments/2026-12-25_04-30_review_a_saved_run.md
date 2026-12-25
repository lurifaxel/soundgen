# Experiment: can a saved run, rebuilt on the practice desk, say what limited it?

## Status
- `done`. Simulated only. Nothing was played and nothing ran on the Mac.
- Start time: 2026-12-25:04-12 UTC
- End time: 2026-12-25:04-35 UTC

## Purpose
The person's time at the desk is the bottleneck. After each live run, say what limited it and the one next
thing to try, from what the run saved.

## Hypothesis
If the desk is set up with a run's own readings, the reason a run fell short will show: weak speakers, rough
readings at the phone, sound stalls, or something the run did not record.

## Control
The same review code and settings for every run.

## Variable
What is wrong in each practice run.

## Primary Metric
Whether the review names the cause that was put in.

## Stop Condition
One pass over the cases.

## Setup
- `noise_cancelling/practice/from_run.py` and `review.py`, run by `scripts/review_run.py`.
- From the run: hum pitch and level, speaker paths at the MacBook microphone, each ear's noise and speaker
  paths from its holds, what the holds leave unexplained at the phone, stalls, volume changes, test level.
- The desk is run three ways, three seeds each: as measured, phone without noise of its own, speakers twice
  as strong at the ears.
- Commit hash: the one that adds this note.

## Run Command
```bash
./.venv/bin/python scripts/review_run.py <session folder>
```
The practice runs were `SCENARIOS` of `scripts/practice_run.py` (seed 1) and four made for this with a
throwaway script: ears turned after the holds, much noise at the ears, weak speakers with noise at the ears,
and a stall in every hold.

## Results
| Practice run | What was put in | Review's answer | Right? |
| --- | --- | --- | --- |
| baseline | nothing | passes, listen next | yes |
| quiet-speakers | speakers 10 dB weaker | speakers too weak (3 dB at best) | yes |
| phone-stays-locked | phone locked | unlock the phone | yes |
| stall-while-cancelling | one stall, mended | passes, stall mentioned | yes |
| bathroom-run-22-36, hum-run-22-05 | stalls, volume, faint ear | passes, stall mentioned | yes |
| ears turned after the holds | left speaker paths changed | gap to the desk that nothing recorded explains | yes, as far as the data goes |
| noise at the ears | unsteady ears | no hold passed | yes, but the noise cannot be told from a moving phone |
| weak and noisy | speakers -5 dB, unsteady ears | left: speakers; right: its hold never passed | yes |
| stall in every hold | stalls | stalls, close other programs | yes |
| baseline cut off in the right hold | no report | cut off, run again | yes |

About 40 s per run with an ear measured, on four cloud cores.

## Decision
- `promote`: use it after each live run.

## Conclusion
It names the large causes. Its limits:
- The desk's own reading scatters widely above about 15 dB (13 to 44 dB in the baseline), so figures are
  shown as "20+" there and only a gap over 6 dB counts as unexplained.
- A moved phone, a moved head and a changed noise look alike.
- Only the loudest tone is rebuilt, quick runs are not, and the noise's own wander is not copied.
- The desk and the review share one model of the room, so these checks show the logic works, not that the
  model matches a real room.
- Not checked on a real run: the sessions of 22:05 and 22:36 are not in the cloud (no Hugging Face login
  here), and neither got as far as a reduction.

## Next Step
Run it on the next live run, and on the two earlier sessions when the Mac is free:
`./.venv/bin/python scripts/review_run.py runs/sessions/20261224-223651-004291`

## Notes
The "rough readings" and "speakers twice as strong" answers are covered by unit tests only; no practice run
ended that way.

## Added 05:32 UTC: the review at the end of `live_run.py`
`live_run.py` now runs the review after the run's summary is saved and shown. Checked with one rehearsed run
(`python scripts/live_run.py --rehearse --no-camera --hold-sec 10`, made-up room, no sound): both ears passed
(21.8 and 23.0 dB in the made-up room) and the review printed what limited it and the next command. A
failing review and one over 150 s are covered by unit tests. Not tried on the Mac.

## Added 05:48 UTC: Ctrl-C during a run
Ctrl-C used to end `live_run.py` before the review, and could cut off `first_run.py` while it was saving. It
now waits for the run to finish. Checked with a rehearsed run sent SIGINT at a prompt: it saved, showed the
summary and reviewed it ("ended before an ear was checked: interrupted"). Made-up room, no sound.
