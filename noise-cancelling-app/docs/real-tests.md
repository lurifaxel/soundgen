# What still needs the real hardware

Everything below has only been simulated or tested on made-up input. Keep this list current: add a check when a
change needs one, and delete it when a note in `experiments/` has its result.

## The one sitting

1. Other Mac: double-click `Player.command`.
2. This Mac: double-click `RealTests.command`. Scan the code it shows with the Pixel, tap Start microphone, prop
   the phone where one ear would be, press Enter and leave.
3. About 20 minutes later it beeps: the part that needs you. 5 minutes of listening with nothing to press (does it
   stay quiet, then move the Mac), then about 5 minutes in the Mac app following your ears, which can be skipped.

Before the first sound, whoever runs it claims the hardware line in [AGENTS.md](../AGENTS.md). If `RealTests.command`
is missing, the checkout is behind: `git pull` on `main` once. `--unattended` and `--ears` run one half only, and
`--player <address>` is for when the other Mac's address is not the default. Results:
`runs/real-tests/<time>/summary.txt`.

## Needs nobody (after the set-up)

| Check | Settles | Pass | Change |
| --- | --- | --- | --- |
| stall | Always-on turns its paths after a sound stall and carries on | after each "stalled" line the tone is quiet again within 10 s, and no "checking the speakers again". Says something only if the Mac stalls, which `scripts/always_on.py --no-big-buffer` with the Mac busy brings on | [note](experiments/2026-12-31_21-30_always_on_through_a_sound_stall.md) |
| phone beside | Gives the kept setting the next step starts from | `RESULT: PASS` (3 dB or more at the phone) | - |
| hum | Ear mode with `--continuous` (off by default since 2026-12-31), the delay read from the sound system (PR 451), off-pitch tones played ahead (PR 457), each tone predicted ahead | `with` at least as good as `without`; delay taken 150 to 220 ms, not exactly 200; "the speakers are not heard as at the speaker test" rare | [delay](experiments/2026-12-31_17-00_follower_delay_and_settings.md), [timing](experiments/2026-12-31_18-00_off_pitch_tones_played_out_of_step.md) |
| ear mode, much sound in hand | The "without" half of the hum check now runs this way (0.94 s delay), so no run of its own | it measures both ears, no stall stops it, and 3 dB or more at the phone | [note](experiments/2026-12-31_23-00_ear_mode_on_the_large_buffer.md) |
| jbl | Only if the JBL is connected: could it join as a third speaker? | its lines say the tones hold | - |

## Needs your ears or hands

| Check | Settles | Pass | Depends on |
| --- | --- | --- | --- |
| quieter | A person hears less, and it stays that way | yes, the whole time. On 2026-12-31 only at times: the tone "seemed to grow" and was left alone | in the sitting; [note](experiments/2026-12-31_20-32_one_sitting_of_real_tests.md) |
| steady | Stays quiet for a whole listening run, after the changes of 31 December (kept settings over 2.5 times unused) | quiet all but the first 15 s of 3 minutes, no "seemed to grow" | in the sitting; [note](experiments/2026-12-31_22-40_the_kept_setting_that_tripped_the_stop.md) |
| dip | The two second check of the speakers, once a minute at most (PR 461) | not noticed, or does not bother | in the sitting; [note](experiments/2026-12-31_18-45_always_on_checks_its_speakers_now_and_then.md) |
| moved | Always-on recovers when the Mac is moved a hand's width | quiet again within a minute, by itself | in the sitting; [note](experiments/2026-12-31_16-20_always_on_recovers_by_itself.md) |
| above 160 | The Mac app's phone step on a 200 to 300 Hz hum: kept, and quieter to the ears, not only at the phone | quieter where the head is, not louder nearby | after the sitting, if there is time; [note](experiments/2026-12-31_22-10_measured_hums_above_160_hz.md) |
| any pitch | "Try the hum at X Hz" in the Mac app on a steady 60 Hz and 700 Hz tone, adjusted with Fine-tune | says whether off and on differs to the ears, and never louder after "No" | after the sitting, if there is time; [note](experiments/2027-01-01_08-30_any_hum_from_50_to_1000_hz.md) |
| follow ears | "Follow my ears" on the 700 Hz tone, camera on; then move the head about 5 cm each way | both ears stay quieter, and never louder; each asked position is reached without giving up | in the sitting, after the phone step; [note](experiments/2027-01-01_09-04_the_app_follows_your_ears_for_high_hums.md) |
| head moves | Then, camera switch on, move the head 20 cm from where the 700 Hz tone was set | it fades out, and back on return; not louder | after the sitting, if there is time |

## Not in the sitting

| Check | Why not | When |
| --- | --- | --- |
| Hum Hunter's before/after button on a phone with headphones (PR 434) | needs no other Mac and no setup: `python scripts/hum_hunter.py`, scan, save a steady spot, listen | any time |
| Mac app starting with the microphone at 44.1 kHz (PR 478): it passed only with 48 kHz already set | needs the app and the other Mac playing 120 Hz | next sitting: set 44.1 kHz in Audio MIDI Setup first, pass is `PASS: playing against 120 Hz` ([note](experiments/2026-12-31_20-32_one_sitting_of_real_tests.md)) |
| Ruler video, to judge face tracking | the app follows the head by MediaPipe's face model (PRs 510, 511); the ruler video with --save-video would settle how good that is on a real face | if "follow ears" fails on tracking; [how](experiments/2026-12-23_07-35_ruler_check.md) |
| Bathroom pump stand-in (PR 430), optional | judged not worth work of its own | [commands](experiments/2026-12-31_15-20_what_hum_would_be_clearly_quieter.md#ready-for-hardware) |
| iPhone as the Mac's microphone (PRs 441, 442) | **needs a newer iPhone** (XR or later): axel's is old | when there is one: `iPhoneCheck.command`, pass is `overall PASS` |
| Optional: the old iPhone on the hosted page, and are its one-second glitches gone (PR 422)? | the Pixel does the sitting | `python scripts/web_phone.py --hosted`, scan with the iPhone, leave it 2 minutes by a steady tone: 0 damaged stretches ([note](experiments/2026-12-29_19-05_iphone_page_glitches.md)) |
| This Mac's shortest sound delay | only a figure, no pass or fail | `python scripts/delay_probe.py` |
| The Mac app's phone step with a real phone: code scanned, Measure pressed beside your head ([app](../mac/README.md)) | needs you and the phone at the app's window | after the app has passed the sitting's check |
| The Mac app's camera switch: quiet about 10 s after you leave, back when you return | needs a person to leave the desk | same visit as the phone step |
