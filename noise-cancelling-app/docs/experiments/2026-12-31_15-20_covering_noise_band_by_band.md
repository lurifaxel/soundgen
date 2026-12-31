# Experiment: can the covering noise that follows the room pump less and be quieter? (simulated)

## Status
- `done`. Cloud container, 2026-12-31, about 15:05 to 15:20 UTC. Nothing was played or recorded.

## Purpose
[Following the room](2026-12-31_15-10_covering_noise_that_follows_the_room.md) swung 10 to 13 dB. Make it quieter
and calmer. Also: what a faded drone sounds like, and what helps against sharp sounds.

## Method
`python -m noise_cancelling.simulate_masking_bands`, on the same stand-in talk, music and noise bursts. Rules:
steady; following the room as a whole or third-octave band by band; rise 50 ms and fall 1.5 s ("fast") or 0.5 s
and 4 s ("slow"). Each rule's strength is set so that the same share of the sound gets through, on a scale like
the speech intelligibility index. Delay 60 ms; the app's own noise taken off the microphone perfectly.
Throwaway scripts made the previews, and faded the 120 Hz tone by 14 dB in the public recording 885722.

## Results
60% of the sound gets through. "Louder": the room on average. "Gaps": between the sounds.

| Rule | Talk: louder / gaps / swing | Music: louder / gaps / swing | Sharp sounds: louder |
| --- | --- | --- | --- |
| steady | 14.5 / 14.4 / 3 dB | 15.3 / 15.2 / 3 dB | 10.8 dB |
| whole room, fast | 13.5 / 8.7 / 11 dB | cannot | 9.9 dB |
| band by band, fast | 10.2 / 5.2 / 13 dB | 12.5 / 5.4 / 13 dB | 9.1 dB |
| band by band, slow | 11.2 / 9.3 / 8 dB | 12.9 / 8.3 / 10 dB | 9.7 dB |

- At 45% only steady and, for sharp sounds, the other rules get there; all need 13 to 20 dB.
- "Cannot": not within 15 dB over the rush (whole room) or 18 (band by band).
- Sharp sounds: no rule saves more than 2 dB over steady.
- Recording 885722 with its drone faded 14 dB: 6 dB quieter unweighted, 2 dB(A). A louder, clearer drone than in
  the home spots. On 491751 (100 Hz, weaker) the same gives 1.6 and 0.1.

## Limits
The share that gets through is a level measure, not hearing; its numbers do not compare with the earlier note's
"sticks out". Stand-in sounds, one take each. Sound spreading to neighbouring pitches is ignored.

## Decision
`keep` band by band as the candidate. Ears must choose between fast and slow.

## Listening verdict
axel, 2026-12-31 15:09 UTC, on the stand-in previews: "Tack clips seem worse with noise. Drone is perhaps a slight
touch better when handled" ("tack" read as talk). So the covering noise made talk worse to the ear although the
scores here said it helped: **these scores do not predict preference.** Covering talk is `discard`.

## Next Step
None for covering noise on talk.
