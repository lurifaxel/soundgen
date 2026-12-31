# What still needs the real hardware

Everything below has only been simulated or tested on made-up input. Keep this list current: add a check when a
change needs one, and delete it when a note in `experiments/` has its result.

## The one sitting

1. Other Mac: double-click `Player.command`.
2. This Mac: double-click `RealTests.command`. Scan the code it shows with the Pixel, tap Start microphone, prop
   the phone where one ear would be, press Enter and leave.
3. About 10 minutes later it beeps: the part that needs you, about 5 minutes. It asks what it needs to know.

Before the first sound, whoever runs it claims the hardware line in [AGENTS.md](../AGENTS.md). If `RealTests.command`
is missing, the checkout is behind: `git pull` on `main` once. `--unattended` and `--ears` run one half only, and
`--player <address>` is for when the other Mac's address is not the default. Results:
`runs/real-tests/<time>/summary.txt`.

## Needs nobody (after the set-up)

| Check | Settles | Pass | Change |
| --- | --- | --- | --- |
| new tone | Always-on on the small sound buffer | `RESULT: PASS`, sound delay about 0.2 s, not widened, speakers not checked anew while nothing moved | [note](experiments/2026-12-31_18-15_always_on_on_the_short_buffer.md) |
| stall | Always-on turns its paths after a sound stall and carries on | after each "stalled" line the tone is quiet again within 10 s, and no "checking the speakers again". Says something only if the Mac stalls | [note](experiments/2026-12-31_21-30_always_on_through_a_sound_stall.md) |
| phone beside | Gives the kept setting the next step starts from | `RESULT: PASS` (3 dB or more at the phone) | - |
| kept tone | A kept tone starts fast | `RESULT: PASS`, played from 12 s or sooner | [note](experiments/2026-12-31_16-50_always_on_starts_a_kept_tone_at_once.md) |
| hum | Ear mode and the Quiet window: continuous following, the delay read from the sound system (PR 451), off-pitch tones played ahead (PR 457), each tone predicted ahead | `with` at least as good as `without`; delay taken 150 to 220 ms, not exactly 200; "the speakers are not heard as at the speaker test" rare | [delay](experiments/2026-12-31_17-00_follower_delay_and_settings.md), [timing](experiments/2026-12-31_18-00_off_pitch_tones_played_out_of_step.md) |
| phone page | The hosted page with a real phone over Wi-Fi (PR 438) | it connects (the scan is the one hand needed) | [note](experiments/2026-12-31_16-20_hosted_phone_page_in_a_browser.md) |
| mac app | The native Mac app on a real MacBook ([app](../mac/README.md)): builds, joins its own microphone and speakers, quiets a played hum. The sandbox already lowers the volume on GitHub's virtual Mac | `PASS: playing against 120 Hz` | Swift from the Command Line Tools on this Mac |
| jbl | Only if the JBL is connected: could it join as a third speaker? | its lines say the tones hold | - |

## Needs your ears or hands

| Check | Settles | Pass | Depends on |
| --- | --- | --- | --- |
| onset | A tone that now starts within 0.1 s does not click | no click or thump | in the sitting |
| quieter | A person hears less, not only the microphone | yes | in the sitting |
| dip | The two second check of the speakers, once a minute at most (PR 461) | not noticed, or does not bother | in the sitting; [note](experiments/2026-12-31_18-45_always_on_checks_its_speakers_now_and_then.md) |
| moved | Always-on recovers when the Mac is moved a hand's width | quiet again within a minute, by itself | in the sitting; [note](experiments/2026-12-31_16-20_always_on_recovers_by_itself.md) |
| ruler | Video with known distances, to judge face tracking for the Mac app | each step done; the tracker comparison comes later | a ruler; [how](experiments/2026-12-23_07-35_ruler_check.md). The sitting asks |

## Not in the sitting

| Check | Why not | When |
| --- | --- | --- |
| Quiet window at a desk with continuous following (PR 455): quiet holds, and the fine-tune slider changes what you hear | the sitting runs the command line, not the window | `Quiet.command` with the phone, a steady hum playing: pass is quieter by ear, the slider is heard, nothing swells |
| Hum Hunter's before/after button on a phone with headphones (PR 434) | needs no other Mac and no setup: `python scripts/hum_hunter.py`, scan, save a steady spot, listen | any time |
| Apple's face tracking against the ruler video | the Apple tracker is not built yet | after the ruler video |
| Bathroom pump stand-in (PR 430), optional | judged not worth work of its own | [commands](experiments/2026-12-31_15-20_what_hum_would_be_clearly_quieter.md#ready-for-hardware) |
| iPhone as the Mac's microphone (PRs 441, 442) | **needs a newer iPhone** (XR or later): axel's is old | when there is one: `iPhoneCheck.command`, pass is `overall PASS` |
| Optional: the old iPhone on the hosted page, and are its one-second glitches gone (PR 422)? | the Pixel does the sitting | `python scripts/web_phone.py --hosted`, scan with the iPhone, leave it 2 minutes by a steady tone: 0 damaged stretches ([note](experiments/2026-12-29_19-05_iphone_page_glitches.md)) |
| This Mac's shortest sound delay | only a figure, no pass or fail | `python scripts/delay_probe.py` |
| The Mac app's phone step with a real phone: code scanned, Measure pressed beside your head ([app](../mac/README.md)) | needs you and the phone at the app's window | after the app has passed the sitting's check |
| The Mac app's camera switch: quiet about 10 s after you leave, back when you return | needs a person to leave the desk | same visit as the phone step |
