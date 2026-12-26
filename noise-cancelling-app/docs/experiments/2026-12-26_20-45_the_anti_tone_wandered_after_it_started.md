# The anti-tone wandered after it started (replay, written afterwards)

No new sound was played: this reads the saved `events.jsonl` of the phone-propped runs.

## Question

Why did the built-in check say 21 to 24 dB quieter and the checks seconds later only 6 to 14 dB?
Runs `20261226-202452-057016` and `20261226-202734-652491`.

## Found

- The MacBook hears the speakers about four times louder than the noise, so the noise's phase worked out while
  playing (heard minus speakers) scatters by 0.1 to 0.3 rad.
- `SteadyFollower` put each of these into the phase and fitted the pitch to them. The pitch it used jumped
  between -0.085 and +0.13 rad/s within single runs, while the silences between show it never moved by more
  than a few thousandths. A pitch 0.1 rad/s off is 0.3 rad in 3 s, which is -10 dB.
- Replaying only the noise's phase, holding the command from the last silence did better than following, in
  most runs by several dB, when the pitch was right.

## Changed

`solve/steady_follow.py`: hold the phase heard in silence; take off the offset seen in the first 2.5 s; move
only when what is heard stays more than 0.25 rad away for 3 s; take the pitch from silences at least 5 s apart.

## What the replay says, and does not

Feeding the recorded noise phase (heard minus speakers) to the old and new follower, error of the command
against the noise, in dB (lower is better), calibrated pitch:

| run (20261226-) | old | new |
|---|---|---|
| 202452 | -12.2 | -15.6 |
| 202734 | -14.2 | -10.0 |
| 200824 | -11.9 | -12.2 |
| 201410 | -19.5 | -25.8 |
| 201133 | -20.9 | -25.0 |
| 185945 | -4.5 | -8.8 |
| 180824 | -13.9 | -7.6 |

Mixed: better in most, worse in two. The replay's "true" noise phase is a straight line through the silences,
which is wrong for a 140 s stretch without one (180824), and its silences are taken from wherever the old run
happened to be quiet. It does not settle it. A real run with the phone propped does.

## Next

Repeat the phone-propped `--unattended 30` run and compare the checks with the built-in figure. If the checks
come within a few dB of it, keep this; if not, revert it.
