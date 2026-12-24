# Experiment: fine-tune the anti-tone with the phone at the ear, simulated

## Status
- `done`. Simulation only: nothing was played and no hardware was used.
- Start time: 2026-12-24:22-05 UTC
- End time:   2026-12-24:22-35 UTC

## Purpose
After calibrating, the phone never hears whether the sum came out right at the ear. Does one more
visit to each ear, while the anti-tone plays, make the ears quieter, and does it last once the
phone is put down?

## Hypothesis
If the phone visits each ear again and the aim is corrected from what it still hears there, both ears
get at least 3 dB quieter than with today's calibration, and no room gets louder, because the
correction takes out errors of the earlier measurement.

## Control
The scene and code of [the simulated calibration](2026-12-23_05-30_simulated_calibration.md): same
rooms and noises, today's `EarFollower` following with the MacBook microphone.

## Variable
No fine-tuning; left ear only; left then right; the same plus a second visit to the left; a version
that ignores what a change does at the other ear; and, as a ceiling, the aim that is exactly right
where the phone was held, with no reading error at all.

## Primary Metric
Extra reduction at each ear in dB over no fine-tuning, median of 100 rooms, at 100, 200, 300, 500
and 800 Hz. Also the share of rooms where an ear ends up more than 1 dB worse.

## Stop Condition
Stop if the median gain is under 3 dB with realistic errors; do not add it to the session then.

## Setup
- Phone held 2 cm off each ear, head moved 2 cm between calibrating and fine-tuning, hand wobbling
  3 mm, 1% noise per reading. The head then moves 0, 2 or 5 cm after the phone is put down.
- The correction uses only the level at the phone: the level as it is, then with three small changes a
  third of a turn apart. The changes are chosen so that, as calibrated, the other ear hears none.
- Limits: a test change at most a quarter of the anti-tone, all changes together at most half of it,
  the usual speaker cap, and a correction is kept only if the phone then hears at least 0.9 dB less.

## Run Command
```bash
python -m noise_cancelling.simulate_finetune
```
About 80 s on 4 cores. The other conditions add `--off-ear-cm 0` or `5`, `--mic-noise 0.03`,
`--speakers-db -1 --speakers-deg 15`, `--moved-cm 5`, `--rounds 2`, `--wobble-cm 0`, and, with every
error off, `--off-ear-cm 0 --wobble-cm 0 --mic-noise 0.0001 --moved-cm 0`.

## Results
Left then right, head 2 cm further after putting the phone down. Left / right ear, median:

| Tone | Without fine-tuning | Fine-tuned | Gain | Ceiling gain | Rooms with an ear over 1 dB worse |
| --- | --- | --- | --- | --- | --- |
| 100 Hz | 12.5 / 11.9 dB | 12.0 / 13.2 dB | 0.3 / 0.4 | 0.0 / 0.1 | 27% |
| 200 Hz | 14.5 / 12.8 dB | 14.9 / 13.7 dB | 0.7 / 0.7 | 0.6 / 0.9 | 44% |
| 300 Hz | 11.0 / 11.0 dB | 11.0 / 12.4 dB | 0.0 / 0.7 | 0.6 / 0.9 | 47% |
| 500 Hz | 10.7 / 8.0 dB | 10.3 / 10.1 dB | 0.1 / 1.0 | 0.9 / 0.9 | 51% |
| 800 Hz | 7.7 / 7.2 dB | 9.9 / 7.4 dB | 0.9 / 0.5 | 1.1 / 1.3 | 48% |

The gain is the median of each room's own gain, so it is not the difference of the two medians.

- **No condition reaches 3 dB at both ears.** The single best median was 3.3 dB at one ear and 1.4 at
  the other (800 Hz, head moved 5 cm before fine-tuning, with a third visit). Otherwise the best was
  about 2 dB, with that move, with 3% noise per reading, or with speakers 1 dB quieter and 15 degrees
  later than calibrated.
- **The ceiling is low too.** A faultless reading at the phone gains about 1 dB in the base case and
  at most about 4 dB (head moved 5 cm, 800 Hz). A better search
  would not help.
- **The other ear.** Ignoring it costs a median 2.4 dB at the left ear at 200 Hz. Allowing for it,
  tuning one ear leaves the other about the same in the median room, but not in the worst tenth, and
  a second visit to the left adds 0.4 dB or less in the base case.
- **After putting the phone down.** The gain is smaller still with more head movement: at 200 Hz
  0.9 / 0.8 dB, 0.7 / 0.7 and 0.4 / 0.4 after 0, 2 and 5 cm. The MacBook microphone takes over, as in
  a session. A phone left on the desk is not part of the design and was not simulated.
- **Time.** About 15 s of holding still per ear, 30 s for both, plus moving the phone.
- **Safety.** The follower never gave up. While tuning, the ear being tuned was at some moment louder
  than with no anti-tone in 5% of rooms at 100 Hz and up to 38% at 800 Hz, by up to 24 dB relative to
  the noise at that ear. The limits bound what the speakers play, not what an ear hears.
- **Why.** With every error off and the head still, calibration alone gives 30 / 27 dB at 500 Hz.
  Moving the head 2 cm after that leaves 13 / 13 dB. An aim exact at one place is wrong 2 cm away,
  and fine-tuning is one more measurement at yet another place.

## Decision
- `discard`: not added to the session or the guided run.

## Conclusion
The hypothesis is wrong. A second visit to each ear gains about 1 dB or less, well under the 3 dB pass
mark, and leaves an ear worse in many rooms.

## Next Step
Milestone 2 of the [roadmap](../roadmap.md) can be skipped. What limits the ears here is the head moving,
which is what milestone 5 (following the head) is for.

## Notes
- One steady tone from one source; the speakers are exact and linear apart from the change named
  above; reflections from the hand and phone are not modelled
  ([ADR 0006](../adrs/0006-simulate-the-ears.md)).
- Only one correction method was tried. The ceiling row does not depend on it.
- A review found that each visit to an ear started the half-of-the-anti-tone limit afresh. With the
  limit now counted from the calibrated aim, the base case rerun moves no median gain by more than
  0.4 dB, so the tables above (from before) and the conclusion stand.
