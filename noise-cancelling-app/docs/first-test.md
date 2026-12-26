# The first test on the Mac

One guided run that tries cancelling at both ears and saves what is needed to work on it
afterwards without the hardware. About ten minutes. On hardware it has run with a tone the Mac played itself
([results](experiments/2026-12-24_20-05_first_cancelling_run.md)); a noise in the room and `--positions` are
untried.

> **Before playing through real speakers.** Start with a quiet noise and a low volume, keep your
> hand near the volume key, and press Ctrl-C if it gets louder. This holds for
> `scripts/first_run.py` and `scripts/run_ears.py`; use `first_run.py` first, as it saves what
> happened. Both were checked in [simulation only](experiments/2026-12-23_14-00_check_after_fixes.md).

No separate speaker? A steady hum already in the room will do, such as a fan. In a quiet room, run the
[quiet-room test](quiet-test.md) instead: it answers questions 2 and 3 [below](#what-the-first-session-should-find-out).

## Before

1. Set up as in the [runbook](runbook.md#before-every-run), with a low volume, as the setup otherwise sets it to
   100 (`first_run.py` starts at 40, and turns up to at most 75 if the noise is too loud to match, and `run_ears.py` turns it down to 40, see `--max-volume`): `python scripts/prepare_phone_testbed.py --mac-output-volume 40`. It must end with `"ok": true`.
2. `pip install -r requirements-camera.txt`, and allow the terminal to use the camera and microphone.
3. Put the noise speaker, if you use one, where it will stay, and sit where you will stay. Keep the noise quiet:
   the MacBook speakers seem to compress when driven hard.
4. In Control Centre, set the microphone mode to Standard if it is offered. Do not touch the lid,
   the volume or anything on the desk during a run. A stall or a volume change while cancelling is mended:
   the anti-tones fall silent, the speaker test is played again, and cancelling goes on.

## Run

```bash
python scripts/first_run.py --source-wav hum.wav
```

Leave out `--source-wav` to work on a hum already in the room. It asks two questions about the
desk, then walks through these steps. Each says what to do and waits for Enter.

| Step | You do | It checks |
| --- | --- | --- |
| Listen | sit still | there is a steady tone |
| Speaker test | sit still | both MacBook speakers are heard |
| Left ear, right ear | hold the phone at each ear | the phone hears the speakers, and the two ears differ |
| Cancel | put the phone down | |
| Check | hold the phone at each ear again | how much quieter, with the anti-tones on and off |

**If the hum gives little, use a tone from a TV or tablet.** A higher tone is much easier for the MacBook
speakers to cancel than a 100 Hz hum.

1. On the tablet, or a browser on the TV, search for "online tone generator" and set it to **400 Hz**, sine.
2. Put it 2 to 3 m from you, not on the MacBook's desk, and leave it there.
3. Play it clearly louder than the hum, but comfortable. Turn off the TV's or tablet's sound effects and
   notifications.
4. Start the run with the same command as for the hum. The line "the MacBook hears ..." should say about
   400 Hz. If it says about 100 Hz, stop with Ctrl+C, turn the tone up a little and start again.
5. Leave the tone on until the run ends, and keep your head still: at 400 Hz the quiet spot is small.

No second speaker and no steady hum? The Mac can play the noise itself:

```bash
python scripts/first_run.py --mac-tone 800
```

It runs every step on the real hardware. The reduction it reports says little about a noise in the
room: the noise comes out of one of the speakers that cancel it, so playing its opposite there
silences it everywhere.

## Following your head

```bash
python scripts/first_run.py --source-wav hum.wav --positions 4
```

It asks you to move your head about 8 cm right, left, towards the screen and away from where you
started, and hold the phone at each ear there: eight holds. While cancelling, the camera then keeps
the aim on your head. At the end you move 5 cm to the right and it measures each ear twice:
re-aimed, and with the aim left as it was. Leave `--mac-tone` and `--no-camera` out. Do a run with one
position first.

The anti-tones go off by themselves, and say why, when the camera has not seen your face for about
3 s, or your head is more than 3 cm outside the places measured. They come back when it sees you there
again. Far from the measured places they could be louder than nothing, and the app cannot hear that.
This does not cover a camera that reports the wrong place: if it gets louder, press Ctrl-C.

What to expect in simulation with a camera 1.5 cm off, median room, 200 to 500 Hz:

| Head moved | Aim left as it was | Re-aimed, 4 positions |
| --- | --- | --- |
| 5 cm | 8 to 13 dB | 13 to 18 dB |
| 10 cm | 4 to 10 dB | 9 to 14 dB |

Fewer positions lose 2 to 3 dB
([why](experiments/2026-12-24_22-55_fewer_holds_for_following_the_head.md)). At 800 Hz and above, a
10 cm move leaves little, and in some rooms it gets louder than with no anti-tone. The head moves only
need to be rough: the camera records where you went. This has not run on hardware.

If the anti-tones run away, everything is silenced and the run stops: something on the desk or in
the sound settings changed, or the noise got louder. It also warns if the speakers do not scale
with level, if their paths changed during the run, if audio was lost or the volume changed.

When a step fails it says why. Press Enter to try again, `c` to go on anyway, or `q` to stop.
What was measured up to then is kept. At the end it prints what it saw next to what the
simulator assumed, and `yes` where they agree.

Options: `--positions`, `--no-camera`, `--save-video`, `--phone-audio`, `--debug` (a browser page showing what the camera
sees and the sound levels), and any
option of `scripts/run_ears.py`. To check the camera by itself first, see
[the ruler check](experiments/2026-12-23_07-35_ruler_check.md).

To practise without hardware, with something going wrong if you like:

```bash
python scripts/first_run.py --rehearse --fault "phone not moved"
```

`python -m pytest tests/test_dry_run.py` goes further: it runs the real command in real time with a
fake desk in place of the sound devices and the phone app. Run it after changing the session, the
audio or the phone server, and before a day on the hardware.

## A new low hum, quickly

```bash
python scripts/first_run.py --quick left
```

For a steady hum up to 150 Hz. Instead of the ear holds, hold the phone once about 10 cm out from your left
ear (or `right`) and a little forward. It then measures each ear once with cancelling on, the far one first,
and stops with the anti-tones off if an ear gets louder. `--near-only` takes any pitch and cares about that
ear only; the far one may then get up to 3 dB louder. `--listen` works with it. It uses no saved calibration
and cannot be reused. Simulated only ([note](experiments/2026-12-25_00-40_quick_mode_built.md)): at 100 to
150 Hz about 12 to 14 dB at the near ear and 7 to 8 dB at the far one.

## Listening

```bash
python scripts/first_run.py --listen
```

After the ear checks, put the phone down and sit as you like. Enter switches the anti-tones off and on; `q`
then Enter goes on to a blind test of 8 rounds (`--listen-rounds`). In each round you hear 2 s without the
anti-tones, then 6 s that may or may not have them, and type `o` or `f`. It says how many you got right and
how often guessing would do as well: 7 of 8 happens by guessing 4% of the time. The answers are in
`summary.txt`. It works with `--reuse last` too, and is skipped if the check says an ear got louder or a
reused calibration does not fit. Add it to whatever options the run needs.

## Using a calibration again

```bash
python scripts/first_run.py --source-wav hum.wav --reuse last
```

It skips the ear holds and uses those of the newest finished run (or give a session folder instead of
`last`). Only for the same noise from the same place, with the Mac where it was and you sitting where you
sat: about 1 cm matters at 200 to 500 Hz. It still does the speaker test, then has you hold the phone once
at each ear with cancelling on, and says whether the saved calibration still fits. If it does not, run
again without `--reuse`. A noise at another pitch is refused. Simulated only
([note](experiments/2026-12-24_23-30_reusing_a_calibration.md)): the ear check catches most large moves
but only about half of 2 cm ones.

## What the first session should find out

In this order, because each depends on the ones before. Stop and fix at the first one that fails.

| # | Question | Where to look |
| --- | --- | --- |
| 1 | How far off is the camera on a real face? | the [ruler check](experiments/2026-12-23_07-35_ruler_check.md), no sound needed |
| 2 | Is audio lost, and how long is the delay? | `audio_problems` in `report.json`, the `audio_latency` event |
| 3 | Do the speakers stay the same when played louder, and over the run? | `speaker_level_change`, `speaker_change` |
| 4 | How steady are the noise and the readings? | `mac_scatter`, `noise_change`, each ear's `misfit` |
| 5 | How much quieter is each ear, head still? | `ears`, and `command_share_of_limit` (1 means the speaker cap held it back) |
| 6 | Does re-aiming help when the head moves? | a second run with `--positions 4`: `ears_moved` |

Keep every session folder, also from runs that stopped. They are what the next round of work
without hardware starts from.

## What is saved

One folder per run, `runs/sessions/<UTC time>/`. It stays on the Mac and is not in git.

| File | Holds |
| --- | --- |
| `session.json` | code version, options and settings, your answers, sample rate, camera setup |
| `events.jsonl` | every test tone, command and reading in order, with times; problems; head and ear positions |
| `mac_audio.f32` | all sound from the MacBook microphone and what each speaker was given: float32, three columns, 48 kHz |
| `phone/` | only with `--phone-audio`: the phone's raw sound, 3 s for each reading it took. It adds about 3 s to every reading, so leave it off unless a reading is in doubt |
| `report.json` | results for each ear and the comparison with the simulator |
| `video.mp4` | only with `--save-video` |

The recordings can pick up speech, and the video shows your face. Look before sharing a folder.
A run is some tens of megabytes a minute.

## Afterwards

```bash
python -m noise_cancelling.first_run.replay runs/sessions/<folder>
```

This runs the session's steps again on the saved readings. `different_plays: 0` means the same
code would play the same commands. A small `audio_worst_difference` means the raw sound gives the
same readings as were used live. A replay cannot show what different commands would have sounded
like. For that, the measured room can be run again with other settings:

```bash
python -m noise_cancelling.first_run.what_if runs/sessions/<folder> --max-anti-amplitude 0.3
```
