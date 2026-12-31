# Experiment: should a covering noise rise and fall with the room? (simulated)

## Status
- `done`. Cloud container, 2026-12-31, about 15:00 to 15:10 UTC. Nothing was played or recorded.

## Purpose
The new home spots are mostly talk, music and sharp sounds over a faint rush
([new home spots](2026-12-31_14-25_new_home_spots_and_loop_seams.md)). Cancelling does nothing for those. A
covering noise at one level helps only when loud. Does one that follows the room do better?

## Method
`python -m noise_cancelling.simulate_masking_follow`. Stand-in sounds, not the home recordings: `flite` talk,
made-up music and noise bursts, each 12 dB(A) over a faint rush. The covering noise follows the microphone's
level 60 ms late, rises in 50 ms, falls over 1.5 s, and goes at most 15 dB over the rush. The app's own noise is
assumed to be taken off the microphone perfectly.

## Results
"Sticks out": share of the time with a sound in it that it is above the background, dB(A), 20 ms pieces.
"Gaps": how much louder the room is between the sounds than with nothing added.

| Sound | Nothing | Steady +12 dB: sticks out / gaps | Following: sticks out / gaps |
| --- | --- | --- | --- |
| talk | 73% | 37% / +12 dB | 27% / +6 dB |
| music | 100% | 40% / +12 dB | 12% / +4.5 dB |
| sharp sounds | 56% | 28% / +12 dB | 37% / +4 dB |

- Averaged over the whole minute, following is about as loud as steady +12 for talk and music (+12.4 dB).
- The following noise swings 10 to 13 dB. Whether that pumping is worse than the sound it covers is not known.
- Delay of 20 to 120 ms changes talk and music by 2 points at most. Sharp sounds: 32 to 41%.
- A 5 s fall covers more (talk 21%) but leaves the gaps 11 dB louder; 0.3 s leaves them 3.5 dB louder, talk 39%.

## Limits
"Sticks out" is a level comparison, not hearing: it ignores which pitches the sound and the noise have, and
whether words can still be made out. Real spots, rooms and speakers were not used.

## Decision
`keep` as a candidate. Only ears can judge the pumping.

## Listening verdict
axel, 2026-12-31 15:09 UTC, on the stand-in previews: "Tack clips seem worse with noise. Drone is perhaps a slight
touch better when handled" ("tack" read as talk). So the covering noise made talk worse to the ear although the
scores here said it helped: **these scores do not predict preference.** Covering talk is `discard`.

## Next Step
None for covering noise on talk.
