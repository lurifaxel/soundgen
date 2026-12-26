# Why the 300 Hz anti-tone cut out

Written after the replays, the same evening. No new sound was played.

## Question

In the first buzz run (214842) and the next (221414) anti-tones went silent and came back while the buzz was
steady. Which rule silences them, and can a tone be kept steady?

## Inputs

- `events.jsonl` and `report.json` of both ear-mode runs on axel's Mac. 214842 was run at 182e5c8.
- Replay: the follower is fed the logged MacBook readings, and its commands compared with the logged ones.
  It holds only up to the first difference, since later readings contain the sound of the old commands.
- Made-up desk: `simulate_live_ears.Rig`, with the MacBook hearing its speakers 2-12 times louder than usual
  and differently at the speaker test's level by the ratios measured on axel's Mac.

## Results

- The replay of 214842 at its own code matches the log, and 300 Hz is silenced by the "noise away from the
  silent level" rule (median 1.60 and 1.64 of it, limit 1.6). Its three dropouts are this rule. 221414 too.
- The noise did not change. With its anti-tone off, 300 Hz read 0.87 of the first silent reading; with it on,
  the MacBook heard 9-10 times that. A few per cent of error in the speakers' path is then as large as the noise.
- The path at the anti-tone's level differs from that at the speaker test: heard over expected was 1.09 at
  150 Hz, 1.18 at 300 Hz and 0.93 (turned 0.3 rad) at 450 Hz. The cause was not tested; a guess is that the
  speakers compress when three tones play at once in the test.
- Made-up desk, before: up to 5 cuts in 40 s, and the ears at 8-9 dB. After: no cuts, 23 and 21 dB. A noise
  that stops still silences all three tones, once.

## Changed

- The follower takes each try's before and after as how the speakers are heard now.
- "Noise away from the silent level" allows for 10 % of the anti-tone as heard.
- Each tone fades by itself, and the log's `silenced` says which rule silenced a tone.
- Rehearsal case: fails if an anti-tone is silenced on a steady buzz. It fails without the change.

## Not tested

No real run with the change. The wider limit also means that, where an anti-tone is far louder than the noise
at the MacBook, a noise that only gets fainter is noticed later.
