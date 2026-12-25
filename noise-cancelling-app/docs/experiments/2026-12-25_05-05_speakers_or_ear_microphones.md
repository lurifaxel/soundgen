# Experiment: more speakers or more microphones, for steady tones at the ears

## Status
- `done`
- Run time: 2026-12-25 about 05:02 to 05:12 UTC. Simulation and web reading only; nothing ran or played on
  the Mac and nothing was bought. The run took 8 minutes on 4 cores.

## Purpose
The person asked what makes the biggest difference, more microphones or more speakers, for steady hums with
today's app.

## Hypothesis
Microphones by the ears gain more than speakers, because head position limits today's result.

## Control
100 rooms at each of 100, 150, 200, 300 and 500 Hz (each moved up to a sixth of an octave), one steady noise
from across the room. Phone held 2 cm from each ear, each reading 4% off, the Mac microphone's following 2%
off (both guesses). Speakers exact and linear, 15 dB above the noise at most (less in the bass for the Mac's).

## Variable
- Speakers: the Mac's two; two 30 cm either side of the head; a third behind; four around; four with the
  phone held at two spots per ear.
- Microphones: the Mac's alone (today); one 5.5 cm from each ear, staying put; one 2 cm from each ear,
  moving with the head.
- Head where it was, or moved 2 or 5 cm in a random direction.

## Primary Metric
Median dB at both ears together, and the share of runs with 6 dB or more at each ear.

## Run Command
`python -m noise_cancelling.simulate_setups --rooms 100`

## Results
```
median dB at both ears together / share of runs with 6 dB or more at each ear

speakers          microphones           moved 0 cm      moved 2 cm      moved 5 cm
Mac's two         mac mic              16.9 /  87%     16.2 /  85%     13.3 /  73%
Mac's two         fixed ear mics       22.2 /  89%     17.6 /  84%     12.3 /  72%
Mac's two         worn ear mics        36.1 /  93%     35.5 /  92%     36.2 /  92%
two beside head   mac mic              21.8 /  98%     20.1 /  95%     15.5 /  82%
two beside head   fixed ear mics       19.7 /  92%     18.9 /  91%     15.0 /  82%
two beside head   worn ear mics        34.5 / 100%     34.5 / 100%     34.9 / 100%
three             mac mic              22.5 /  97%     21.3 /  95%     17.7 /  86%
three             fixed ear mics       23.0 /  98%     21.4 /  95%     17.3 /  87%
three             worn ear mics        38.3 / 100%     38.2 / 100%     38.4 / 100%
four              mac mic              23.4 /  97%     21.6 /  95%     16.8 /  86%
four              fixed ear mics       21.4 /  95%     19.7 /  93%     16.6 /  84%
four              worn ear mics        36.2 / 100%     36.1 / 100%     36.1 / 100%
four, 4 spots     mac mic              25.0 /  98%     23.2 /  97%     17.8 /  87%
four, 4 spots     fixed ear mics       21.3 /  95%     19.7 /  93%     16.5 /  84%
four, 4 spots     worn ear mics        36.2 / 100%     36.1 / 100%     36.1 / 100%

median dB at both ears by frequency, head moved 0 / 2 / 5 cm
speakers          microphones                 100 Hz            150 Hz            200 Hz            300 Hz            500 Hz
Mac's two         mac mic                   18/18/16          20/19/16          17/16/14          17/16/12           13/12/7
Mac's two         fixed ear mics            12/12/11          31/25/18          29/22/15          22/19/12           15/12/7
Mac's two         worn ear mics             13/13/13          45/45/46          44/44/44          37/37/37          29/30/30
two beside head   mac mic                   23/22/19          24/23/19          22/20/15          21/19/15           18/16/9
two beside head   fixed ear mics            21/20/17          22/21/19          20/19/15          19/18/14           11/10/7
two beside head   worn ear mics             36/36/36          37/37/37          35/35/36          34/34/34          27/27/27
three             mac mic                   24/23/20          25/24/21          23/21/18          22/21/16          18/16/11
three             fixed ear mics            24/22/20          25/24/22          25/22/17          22/21/16          17/15/10
three             worn ear mics             39/39/40          41/40/41          40/39/41          37/37/37          32/32/32
four              mac mic                   24/24/19          26/24/20          23/22/17          23/21/16          19/16/10
four              fixed ear mics            22/21/18          23/22/20          22/20/16          20/19/15           13/12/8
four              worn ear mics             37/37/37          38/38/39          37/37/37          35/35/35          29/28/28
four, 4 spots     mac mic                   26/24/20          29/25/20          25/23/18          24/23/17          22/18/10
four, 4 spots     fixed ear mics            22/21/18          23/22/20          22/20/16          20/19/15           13/12/8
four, 4 spots     worn ear mics             37/37/37          38/38/39          37/37/37          35/35/35          28/29/28
```

Against today (Mac's speakers and microphone: 16.9 / 16.2 / 13.3 dB at 0, 2 and 5 cm):

| Single change | dB gained at 0 / 2 / 5 cm | Runs with 6 dB at each ear | Needs |
| --- | --- | --- | --- |
| Two speakers beside the head | +4.9 / +3.9 / +2.2 | 87, 85, 73% to 98, 95, 82% | a $24 speaker pair, no code |
| Third speaker, on top of those | +0.7 / +1.2 / +2.2 | 98, 95, 82% to 97, 95, 86% | 3-output hardware, new code |
| Fixed microphones by the ears | +5.3 / +1.4 / -1.0 | about unchanged | 2-input hardware, new code |
| Worn microphones at the ears | +19 / +19 / +23 | 87, 85, 73% to 93, 92, 92% | 2-input hardware, new code, wires to the head |

## External speakers in the app today
- `first_run.py` and `run_ears.py` pass `--speakers <name>` to the sound system, so any stereo output works
  by name. Never tried on hardware. The window and the quiet test were not checked.
- The app drives exactly two channels. Three or four speakers would be a change to the test turns, the
  tone player, the calibration and the follower.
- Use the headphone jack. USB or Bluetooth speakers run on their own clock, which turns the measured paths;
  the app does not correct that between two devices. Whether the jack shares the built-in microphone's clock
  is not confirmed: check the drift the first run reports.
- Safety: the app's volume limit sets the Mac's volume, not a knob on powered speakers. Set that knob low and
  leave it. `--max-anti-amplitude 0.06` was chosen for the MacBook's speakers.
- Ear microphones need a new feedback controller. A [UMC202HD](https://www.thomannmusic.com/behringer_u_phoria_umc202hd.htm)
  ($55: two microphone inputs, one clock) would do, plus two small microphones (not priced).

## Cost
Prices as read on 2026-12-25: [Creative Pebble](https://us.creative.com/p/speakers/creative-pebble) $23.74.
A 3.5 mm cable comes with it.

## Decision
- `promote` two speakers beside the head as the next hardware to try.

## Conclusion
- Per euro, speakers beside the head help most: about $24 and no code for 2 to 5 dB and clearly more runs
  reaching 6 dB.
- In dB, worn microphones at the ears help far more than any speakers, and make head moves harmless. That
  figure is an upper limit: the microphones' own noise is not modelled, so the 36 dB would not be reached.
- Microphones that stay put beside the head do not survive a 5 cm move.
- A third or fourth speaker is not worth it.
- The hypothesis holds only for microphones that move with the head.

## Next Step
With a speaker pair: run `first_run.py --speakers "External Headphones"` and read the drift and the result.
The camera re-aim already built (`--positions 5`) costs nothing and targets the same head moves
([following the head](2026-12-24_22-35_following_the_head_at_2_to_10_cm.md)).

## Notes
One noise source. Head turns are not modelled. External speakers are taken to have no weak bass, which
small speakers do have near 100 Hz. Figures for today's setup are far above anything measured on hardware.
