# Roadmap

The milestones toward the [goal](../README.md#goal), in order. **The pass marks are proposed, not yet agreed.**

| Milestone | Pass mark (proposed) | State |
| --- | --- | --- |
| 0. A tone the Mac plays itself, head still | quieter at both ears | Done once: [12.8 and 16.7 dB](experiments/2026-12-24_20-05_first_cancelling_run.md) |
| 1. One real room noise, head still | 6 dB quieter at both ears, twice in a row | accepted as good enough by the person's decision (2026-12-25). After it, [passed once: 11.3 and 9.9 dB](experiments/2026-12-25_11-09_both_ears_pass_and_listening.md), a 400 Hz tone, close to the Mac. Not shown: twice in a row, a real low hum, a normal sitting distance |
| 2. Fine-tune at the ear | 3 dB better than without it, and never louder | [tested in simulation, not worth building](experiments/2026-12-24_22-05_fine_tuning_at_the_ear.md): about 1 dB |
| 3. Several tones at once, like a fan | 6 dB on each | |
| 4. Camera accuracy check | within 3 cm of a [ruler](experiments/2026-12-23_07-35_ruler_check.md) | |
| 5. Follow your head, with filters stored for several head positions | for a 5 cm move, 3 dB better than without the camera | |
| 6. Reuse the calibration and stored noises after a restart | within 3 dB of a fresh calibration | [built, simulated only](experiments/2026-12-24_23-30_reusing_a_calibration.md): holds if the desk is within about 1 cm |
| 7. You just sit and listen | you can hear when it is on | [built (`--listen`)](experiments/2026-12-24_23-55_listening_mode_on_the_practice_desk.md); [switching tried](experiments/2026-12-25_11-09_both_ears_pass_and_listening.md), no blind score yet |
| Later: quick mode for new low hums, phone near one ear | 6 dB at both ears for a hum up to 150 Hz | [built (`--quick`)](experiments/2026-12-25_00-40_quick_mode_built.md), simulated only: one hold beside an ear, no saved calibration |

After milestone 1, the next work is following your head (milestones 4 and 5), and milestone 2 is skipped.

A reduction is measured at each ear, anti-tones on against off. The camera check makes no sound and needs
no noise, so it can be done at any time before milestone 5.

Camera aiming [adds little at 100 Hz and below](paths/ear-tracking.md#how-exact-it-must-be), so test
milestone 5 with a higher noise, such as 200 to 500 Hz.

The steps within each path are in [cancel at both ears](paths/both-ears.md#steps) and
[follow the ears by video](paths/ear-tracking.md#steps).
