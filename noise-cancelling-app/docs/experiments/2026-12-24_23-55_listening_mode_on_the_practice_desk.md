# Experiment: the listening mode on the practice desk

## Status
- `complete`
- Run time: 2026-12-24 23:52 UTC. Practice desk only, no hardware. Written after the first runs.

## Purpose
Milestone 7: can the run play the anti-tones while the listener sits, switch them by hand, and test blind
whether they are audible, without losing the stall handling?

## Setup
`python scripts/practice_run.py listen listen-stall baseline`, seed 1, one tone. The made-up listener
answers "on" exactly when the speakers made sound in the last 5 s, so their score checks the mechanics,
not hearing.

## Result
| Scenario | Ended | Blind rounds right | True dB L/R |
| --- | --- | --- | --- |
| `listen` | ran to the end | 8 of 8 | 14/14 |
| `listen-stall` (stall in round 3) | ran to the end | 8 of 8 | 14/14 |

## Conclusion
- Switching, the blind rounds, the count and the mending of a stall work in the practice run.
- Nothing here says whether the reduction can be heard. That needs the listener at the Mac.
- Switching on starts the followers from silence, so it comes in two faded steps over about a second.

## After review
The head's "anti-tones off" and "on again" messages appeared only in rounds that played. They are now held back
in blind rounds, and a round in which one came does not count (rehearsal with the camera losing the face).
A recorded listening session also replays without differences.
