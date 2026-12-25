# Experiment: why the simulated hum runs fail, and what to run first (simulated)

## Status
- `done`
- Start time: 2026-12-25:13-20-00 (approximate)
- End time:   2026-12-25:14-20-00 (approximate)

About an hour of simulation and tests. Nothing was played or written on the Mac.

## Purpose
Find why the 100 Hz hum runs of `2026-12-25_13-20_which_speakers_to_try_next` miss 6 dB at both ears,
improve them in software, and give the first hum run to do with the Mac alone.

## Hypothesis
If the failures come from the level limit on each speaker, sharing the capped output fairly between the
ears will raise the share of runs with 6 dB at both ears.

## Control
Rooms, levels, limit (0.06 per speaker) and reading error of `simulate_next_try`, 400 rooms each.

## Variable
Limit and reading error; how `aim()` shares a capped result; pitch; drift of the Mac's microphone against
microphones near the ears.

## Primary Metric
Share of runs with at least 6 dB at both ears.

## Stop Condition
One pass through the variations.

## Setup
Simulation only. Speaker paths from the runs of 24 and 25 December (volume 40).

## Setup Command
None.

## Run Command
`python -m noise_cancelling.simulate_drift`, `python -m noise_cancelling.simulate_next_try`, and throwaway
variations of the latter's constants.

## Procedure
Vary one constant at a time; replay the changed `aim()` on the measured paths of runs 103541 and 105722.

## Expected Failure Mode
The share does not move: the limit is what it is, and software cannot help.

## Artifacts
Printed tables only.

## Results
**Why 100 Hz fails.** With the hum at full strength, nearly every run sitting back is at the limit. Removing
the reading error changes little (56% to 57%); removing the limit gives 80%, doubling it 85%. At 400 Hz it
is the other way round: halving the error gives 76-88%.

**Fair sharing** (`ear_aim.aim` now counts each ear by how much quieter it gets): 0 to 4 points in
simulation. On the measured paths, run 105722's chance of 6 dB at both ears goes from about 48% to about 65%.
Commands never exceed the limit, and nothing changes when the limit is not reached.

**Microphones near the ears against speakers beside the head**, share with 6 dB at both ears:

| | Mac mic | drift 15% | drift 30% | ear mics |
| --- | --- | --- | --- | --- |
| 100 Hz, Mac sitting back | 55% | 51% | 43% | 50% |
| 100 Hz, Mac up close | 75% | 74% | 64% | 76% |
| 100 Hz, pair beside head | 98% | 95% | 80% | 98% |
| 400 Hz, Mac sitting back | 64% | 59% | 46% | 77% |
| 400 Hz, Mac up close | 70% | 68% | 53% | 87% |
| 400 Hz, pair beside head | 89% | 84% | 64% | 82% |

For a hum, speakers beside the head help more than microphones near the ears. The ear-microphone column
is an upper limit: no microphone noise, and they never move.

**Pitch, Mac speakers only**, loud noise, sitting back / up close. The first row assumes the paths measured at
100 and 400 Hz (400's also for 150 and 200). The second follows today's tone test
(`2026-12-25_13-51_how_loud_low_tones_play`): at the Mac's microphone 150 and 200 Hz came through only about
1.2 times as strong as 100 Hz, not the 3 times assumed.

| | 100 Hz | 150 Hz | 200 Hz |
| --- | --- | --- | --- |
| assumed paths | 56% / 76% | 76% / 80% | 60% / 71% |
| tone-test shape | 56% / 76% | 65% / 73% | 46% / 58% |

So 150 Hz is **not** clearly better than the 100 Hz hum, as first reported. Sitting close, they are about
equal. The tone test heard the speakers from the Mac, not from the ears, so neither row is certain.

## Decision
- `promote`

## Conclusion
Sit close; that is worth far more than any software change found here. The room's own 100 Hz hum is a good
first target. A higher volume or limit would help more, but that limit protects the listener's ears and was
not changed.

## Next Step
The first hum run, Mac alone, simulated at about 3 in 4:

1. Where the hum is, connect the phone by USB and unlock it. Leave the Mac's volume and lid alone.
2. `./.venv/bin/python scripts/hum_check.py` (20 s, listens only). Continue if it names a tone near 100 Hz.
3. `python3 scripts/live_run.py --listen`
4. Sit close, chin about above the Mac's front edge, and keep the head there.

With wired speakers later, one beside each ear and their knob nearly all the way down:
`python3 scripts/live_run.py --listen --speakers "External Headphones"`.

## Notes
The tone test says the speakers play 100 Hz cleanly at full level, not that it is loud enough at the ears:
by the runs of 24 December the limit only about matches the hum from the usual seat.
