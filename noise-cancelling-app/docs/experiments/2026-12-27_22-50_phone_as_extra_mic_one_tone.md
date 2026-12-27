# Experiment: the phone as an extra microphone, one clean tone, by the noise or near the listener (simulated)

## Status
- `done`. Offline, nothing played or recorded. 2026-12-27, about 22:40 to 22:50 UTC. Throwaway scripts.

## Purpose
axel asked whether using the phone as an extra microphone is fully explored. Test one clean tone at 90 to 250 Hz,
against always-on as it is now.

## Method
- 300 made-up rooms per pitch (90, 105, 125, 150; separately 200, 250), image-source echoes, rigid head.
- Always-on: `start_guess` against the command that cancels at the MacBook's microphone, both speakers alike.
- Speaker paths read 5% off (complex).
- Phone near you: it reads noise and speakers where it lies, the app cancels there at 0.7 strength, and the ears
  are scored. The head was then moved 5 and 10 cm.
- Phone by the noise: 10 cm from the noise. It hears the anti-tones about 1/50 as much as the Mac does against the
  noise in these rooms; 1/10 is used for the follow table, as a real desk may be worse.
- Figures: change of the tone's loudness at both ears together. "Louder" is by 1 dB or more.

## From tonight's logs
- 100 Hz by ear (`20261227-220244-426740`): the anti-tone was 16 times the hum at the Mac.
- 200 Hz at the ears (`20261227-214028-208800`): the two ears needed timings 97 degrees apart. Only the two ear
  places were measured, so the logs cannot say what a phone elsewhere would have heard.

## Results
Phone near you, phone 20 cm beside the head's centre:

| | median | 3 dB quieter or more | louder |
| --- | --- | --- | --- |
| 90-150 Hz, always-on | -1.5 dB | 33% | 14% |
| 90-150 Hz, phone | -7.6 dB | 86% | 4% |
| 200-250 Hz, always-on | +6 dB | 8% | 77% |
| 200-250 Hz, phone | -4.6 dB | 66% | 7% |

The place matters (90-150 / 200-250 Hz, median):

| Phone | dB | louder |
| --- | --- | --- |
| 25 cm beside | -7.1 / -3.8 | 6% / 13% |
| 30 cm beside | -6.5 / -2.9 | 9% / 21% |
| 40 cm beside | -5.1 / -1.0 | 17% / 35% |
| 20 cm above the head, on the pillow | -6.6 / -1.7 | 10% / 28% |
| on the chest, 30 cm below | -4.1 / -1.1 | 10% / 23% |

- Moving the head 10 cm after setup cost under 1 dB.
- Speakers driven apart with least effort, as ear mode does with two equal readings, gave the same as one command.
- Using the phone only to silence a guess that makes it louder: louder 2% at 90-150 Hz, but no gain in median.

Phone by the noise. A follower that takes its own sound off with a path 5% wrong, at a perfectly aimed ear:

| Anti-tone against hum at the Mac | Mac follows | phone by the noise follows |
| --- | --- | --- |
| 2 times | 22 dB quieter | 42 dB |
| 8 times | 10 dB, louder 4% | 30 dB |
| 16 times | 5 dB, louder 32% | 24 dB |

- The guess is 1.4 to 1.8 times at 90-150 Hz, so always-on's result did not change with the phone by the noise
  (median -1.5 dB either way). At 100 Hz tonight it was 16 times.
- By-ear mode already stops following above 3 times, which needs no phone.

## Limits
Made-up rooms: no bedding, no pillow against the phone, a rigid head. The phone's microphone at 90 Hz and its clock
over minutes are assumed fine; a steady pitch is assumed. A real desk has given less than these rooms before.

## Decision
Near the listener: `repeat`, on real hardware. By the noise: `discard` for now.

## Conclusion
Not fully explored. A phone put down once near the head is the largest gain found for a tone without an ear
measurement. A phone by the noise only helps where the Mac drowns the hum, and then changes nothing about aim.

## Next Step
A real try needs no new code: `first_run.py --no-camera --max-tones 1`, leave the phone about 20 cm beside the head
at both ear steps, then listen off and on. Not yet rehearsed that way. The app's own decibels are then measured at
the phone, so the listener's ears are the result.
