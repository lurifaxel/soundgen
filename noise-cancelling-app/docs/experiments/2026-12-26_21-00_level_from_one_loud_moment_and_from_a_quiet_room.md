# Two things set the anti-tone's level wrong (from saved logs, written afterwards)

No new sound.

## Rounds of one check 14 dB apart

Runs `20261226-204334-928948` and `20261226-204620-999440`. The anti-tone's phase was held exactly, but its level
was taken from the last silent reading. Some silences read the noise 30 to 40% louder at the Mac (1.56 and 1.71
against about 1.2, in thousandths), and the round that followed played that much too loud: command 0.057 against
0.044, 8 dB quieter at the phone instead of 21.

Changed: the level played is the middle one of the last nine silent readings. One further off than the follower
already tolerates starts them anew.

## Playing into a quiet room

Run `20261226-203857-150603`: the noise player died. Starting again after aiming anew made new followers, which
took the quiet room as the noise's level, so nothing counted as gone. What played was 0.001, a fiftieth of
normal, and the check's -12 dB compared two near silences. The speaker test redone in that quiet also gave a
meaningless pitch (1.5 rad/s), which was kept.

Changed: the noise's level at the Mac is remembered from the measurement and new followers below 0.3 of it stay
silent until it is back. A redone speaker test keeps the earlier pitch.

Neither tried with sound.
