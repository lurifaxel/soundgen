# Runbook

Run commands from `noise-cancelling-app/`. For what the code does, see
[architecture.md](architecture.md).

## Which script to run

| You have | Run |
| --- | --- |
| MacBook and phone, quiet room | `python scripts/quiet_test.py`: measures speakers and phone, cancels nothing. [Guide](quiet-test.md) |
| MacBook and phone, and a steady hum in the room (fan, fridge) | `python scripts/first_run.py`, without `--source-wav`. [Guide](first-test.md) |
| Also a separate speaker to play the noise | `python scripts/first_run.py --source-wav hum.wav`. [Guide](first-test.md) |
| Only the MacBook and a ruler | the [camera check](experiments/2026-12-23_07-35_ruler_check.md) |

All but the camera check need [the setup](#before-every-run) first. If a file named here is missing, your
checkout is old: run `git pull`.

## Once

- Python: `python -m venv .venv`, `source .venv/bin/activate`,
  `pip install -r requirements.txt -r requirements-dev.txt`. For the camera, also
  `pip install -r requirements-camera.txt`
- Mac tools: `brew install switchaudio-osx`, and the Android SDK platform tools (`adb`)
- Phone: Node `22.13.0` or another supported version, USB debugging on, and the app installed
  as a development build. See [the app's README](../mobile/phone-noise-source/README.md).

## As a user would get it

Double-click `Quiet.command` in Finder, or run `./.venv/bin/python scripts/quiet.py`. It starts always-on (below) by itself: what it cancels, on and off, and "is it quieter?". "Improve with phone or
sliders" stops that and asks how to tune it (`--tune` starts there): with your
phone, by ear with sliders, or, once the phone has measured your ears, the same as last time. With the phone, one
window does the rest: it listens for a hum, shows a code for the phone, says where to hold it, and goes quiet. At each ear hold the phone
sideways, straight out, screen towards the Mac, bottom edge at the ear opening, as the window draws it. Its page
stays upright on the phone: Android Chrome locks it (full screen), elsewhere the page turns itself back. "Same as last time" needs no
phone while nothing has moved and the hum is one it has measured (ear mode keeps one for each pitch for a
month). It sets the Mac to volume 55. `--first-time` forgets what was
measured, `--no-camera` replaces the camera with a button.
"By ear, with sliders" (also offered where the phone is asked for; `--by-ear` when testing, which skips the question)
needs no phone: it plays the likely setting
at once and asks "Is it quieter?" (space plays it off and on). Only if not, you slide until it is quietest, twice. "Hardly any difference?"
adds a first slide that raises the level until the hum changes at all.
In simulation that works at 100 and 150 Hz, not from 200 Hz up. What each start asked of you is in
`runs/user/<time>/report.json`. On saved ears and a hum of one tone, "Still hear it? Fine-tune" offers two slides first. Press D to see what the camera sees. Read the [notice](first-test.md) before playing it through real speakers.

While always-on runs, "Put the phone beside your head" (`scripts/quiet.py`) shows the phone's code if its page is not
open yet, then asks for the phone about 20 cm from your head. Always-on plays until you press "It's there"; then it
stops, one measurement is made (about half a minute) and the tone is cancelled where the phone lies
(`scripts/phone_beside.py` is the same without the window). "Back to automatic" returns.

## Always on

`python scripts/always_on.py` quiets low steady hums (90 to 160 Hz) by itself, with no phone and nothing to set.
A hum is taken after about 20 s, also if it starts during talk or music. The speakers are then tried one at a
time, softly, at the pitches of all new hums together, for 10 to 25 s (the hums swell and dip), and the anti-tones
fade in at half strength. A hum that wavers too much to measure is tried again later, without silencing the others.

On one clean tone it starts in about 10 s. The loudest hum is played at full strength.
Each run ends with `RESULT: PASS` or `FAIL` (also `summary` in its `report.json`): it started and stayed on, not
that the ears heard it. Unattended: `python scripts/always_on.py --seconds 60 --expect 150`.

While nothing plays it says every 5 s what it hears and why it is not cancelling it.

- `y`: it got quieter. The playing anti-tone goes to full strength over about 4 s.
- `n`: not quieter. The hums are then tried one at a time, loudest as heard first, at full strength, the others
  silent. `n` moves that hum to its next setting (four, then it is left alone), `y` keeps it and moves on. The screen
  says which hum and setting. `o`: off and on. `q`: stop.
- If a hum seems to grow, everything is silenced and listened to. It fades back in; a tone that grows twice is
  left alone, and after four such times the app stops.
- After a stall or a volume change it is silent for a moment and fades back in; no new test.
- Sliders, in a window over `--ui` (`always_on/ui.py`; the Quiet window will use it): "Fine-tune" opens them at what is playing (timing, then strength 12 dB
  either way, "Search wider" for the whole range) and the cancelling goes on while you slide. "Back to before"
  undoes, and again redoes. From 175 Hz each speaker can be set alone, though no hum that high is taken yet.
  The result is kept per pitch, `--place` (default `desk`) and Mac model in `runs/always-on/settings.json` and used
  at the next start. `n` while it plays forgets it.
- Phone beside the head (`scripts/phone_beside.py`, or the window's button) saves what it found there too, so the next
  always-on start uses it without the phone, within 1 Hz of the same pitch, after one short
  test turn instead of the whole speaker test. A check there under 3 dB forgets it.
- A kept setting plays at full strength by itself; `y` is only asked about guesses. Its speaker check is soft and takes
  one turn. The path is corrected while fading in only where the check or test was unsure, or after a stall.
- With the camera (on by default) it is quiet after 10 s with nobody in view, once someone has been seen.
  `--no-camera` leaves the camera off.

The predicted drop is printed and logged; it is not a measurement. Read the [notice](first-test.md) before playing
it through real speakers. One real run so far: `docs/experiments/2026-12-27_19-20_first_live_always_on_run.md`.

## Bed mode

Double-click `Bed.command`, or run `./.venv/bin/python scripts/quiet.py --bed`. The window is black and full
screen. It asks which ear is up, then has the phone held at that ear only, and closes the camera once it is quiet.
The words go black after 10 seconds; move the pointer to see them. The anti-tones fade in over 15 seconds, fade
down when the Mac hears a rustle or a voice, and never play more than 1.5 times what was measured. The Mac stays
awake. Turn on Do Not Disturb yourself. It does not follow the head, and the Mac cannot hear that you turned over:
press S (or "I turned over") and it switches to the other ear, which needs the phone only the first time. So measure
both sides before sleep: press S, hold the phone, and press S again. The safety stop against a noise that grows does
not end the night: it stays silent for 2 minutes (then 4, then 8) and starts again, then stays off.
`--no-try-again` makes the first stop final. Each ear's measurement is kept apart from the day's (`runs/user/bed-left.json`, `bed-right.json`).

## Masking a fan's rush

Double-click `Mask.command`, or run `./.venv/bin/python scripts/mask.py`. No phone. It listens for 5 seconds,
then fades in a soft sound shaped to the room's noise. It covers the noise up and cancels nothing. `1`, `2` and
`3` turn soft noise, rain and waves on and off (several on are no louder than one), space turns everything off
and back, `+` and `-` change the loudness, `q` quits. It sets the Mac to volume 40 and puts it back afterwards.
For a fan to try it on, play `bathroom-fan` or `bathroom-vent` from another computer
([below](#play-the-noise-from-another-computer)).

## One command for a run at the ears

Connect the phone, unlock it, and run:

```bash
python3 scripts/live_run.py
```

It pulls `main` (a clean checkout on `main` only), installs changed requirements, sets up the phone at
volume 40, and starts `first_run.py --no-camera --debug --max-tones 1`. Options you give are passed to
`first_run.py` on top of those, so `--listen` is enough to listen afterwards. It says in one sentence what is not ready, and where the summary is.

**The same desk and noise again** (Mac, speakers, noise and seat unmoved): skips the ear holds and the
questions about the room.

```bash
python3 scripts/live_run.py --listen --reuse last
```

**The phone on your shoulder while listening** (experimental, off unless asked for): after the checks it is
measured once where you rest it, then helps the Mac's microphone follow the noise, so that the aim holds longer.
The Mac does it alone again whenever the phone cannot be believed. One head position only.

```bash
python3 scripts/live_run.py --listen --phone-spot
```

**Wired speakers** on the headphone jack, one beside each ear (left one on the left):

```bash
python3 scripts/live_run.py --speakers "External Headphones"
```

Turn the speakers' own knob nearly all the way down first: the 40 limit is on the Mac and does not cover it.
The test tones start quieter; if a speaker is not heard, turn the knob up a little and try again.

It then says what limited the run and what to try next. For an earlier run, or another way of running,
this does the same (about a minute, no sound; it keeps the Mac busy, so not while a run is going):

```bash
./.venv/bin/python scripts/review_run.py                  # the latest run, or give a session folder
```

## Quick live mode: no holds, no calibration

The phone stays by your ear and is listened to all the time. It should be quieter there within about 5 to 10 s,
keeps correcting as you move, and learns the tone again if you move too far for that. Tried in simulation only.

```bash
python scripts/web_phone.py
```

The phone warns once about the Mac's own certificate. Without the warning, use the hosted page
([ADR 0010](adrs/0010-hosted-phone-page.md)): `pip install -r requirements-hosted.txt` once, then

```bash
python scripts/web_phone.py --hosted          # https://soundgen-phone.vercel.app
```

Scan the code it shows. Phone and Mac must be on the same Wi-Fi, and the Mac needs the internet to pair.

On the phone, open the address and start the microphone. Then, in another terminal:

```bash
python scripts/live_cancel.py
```

To play a recording as the noise on the JBL speaker, add `--source-wav hum.wav` (made with
`make_hum_loop.py`, [below](#cancel-a-noise)).

It takes up to five tones at once. The loudest is always kept at, and any other that does not get quieter is left
alone (switching off and on tries them again). `--max-tones 1` keeps to the loudest. To score a recording on the
whole sound without any hardware: `python -m noise_cancelling.simulate_live sounds/*.wav`.

Space switches the anti-tone off and on, q stops, both without Enter. A page shows the level at the phone. If it says the
speakers are at their limit, turn the noise down or add `--volume 55`. The quiet spot is at the phone, so keep
it close to the ear: a low tone such as 100 Hz forgives much more distance than 400 Hz.

### Quiet at your ears instead of at the phone

```bash
pip install -r requirements-camera.txt
python scripts/live_cancel.py --ears
```

It starts at your ears. Keys need no Enter, space switches the anti-tone off and on, and `p` moves the quiet to the
phone. The Mac says when: bring the phone to your left ear and hold it there until it says got it (about five seconds),
then the right ear, then put it down. Each reading is tried there with the anti-tone on and off, and taken again,
longer, if the ear does not get clearly quieter. With the camera nothing is pressed; without it, press Enter at each. The quiet is for where your
head was then. `--pause 4` records longer at each ear.

`w` (or `--sweep`) measures a wider area: move the phone about each ear when told (up to 15 cm, forward and back, a
little up and down) until it says that is enough, keeping your head still. `--holds` measures by long holds, at
five head positions with the camera (`--positions`).

Ear mode keeps much sound in hand against stalls, so what it plays is heard about 0.94 s later, and each of its waits
is longer by that. With `--continuous` or `--phone-by-noise`, which follow many times a second, it keeps the Mac's
usual little (0.19 s).

`--continuous` follows a drifting hum every 0.1 s instead of every 0.6 s. Its gain is from simulation; on the Mac
(2026-12-31) it has not yet given a clean run, so it is off by default. Where the Mac hears the speakers more than 6
times as loud as the noise, or with `--adaptive`, `--spots`, `--beside` or an extra speaker, it follows every 0.6 s.

To compare with and without it: `python scripts/compare_following.py`, with `sounds/machine-hum-120Hz.wav` playing
on the other Mac and the phone server running. About 4 minutes; `--twice` runs both again the other way round. It reports the gain over
the whole check, with the anti-tone steady, and per tone.

`python scripts/phone_beside.py` quiets one steady tone with the phone put down once about 20 cm beside your head: it
waits for the tone, asks for one Enter, measures where the phone lies and cancels there. Space off and on, `q` stops;
judge by ear. Tried in simulation only.

`python scripts/phone_beside.py --yes --seconds 3600` does it with nobody there: the phone stays where it was left
(plugged in, its page in front, screen on), nothing is asked, how much quieter the phone hears the tone is measured off
against on early, every 5 minutes and at the end, and the last line says `RESULT: PASS` (3 dB or more at the phone) or
`FAIL` and why. Without `--seconds` it runs a minute. It says nothing about the ears.

`--phone-by-noise` follows the noise from the phone instead of the Mac's microphone: the ears are measured as usual,
then you lay the phone by the noise, well away from the Mac. It helps with tones the Mac cannot hear under its own
anti-tones (tried once, then fixed). To try it: `python scripts/phone_by_noise.py`, wait for QUIET NOW, then space for
off and on and judge by ear, as no microphone is at your ears to check with.

`scripts/predict_ears.py` (parked after its first try) is another way: it predicts the noise's waveform from the MacBook microphone instead of
following tones, and may quiet more of a noise that is not steady, such as a fridge. Tried in simulation only
(`python -m noise_cancelling.simulate_predict_ears fridge.wav`). `python scripts/predict_ears.py` does all of it:
it starts the phone's page and waits for the phone and for a steady hum; hold the phone at each ear for 33 s of soft
sweeps, put it away, then space for off and on, `c` to check at an ear with the phone (25 s), `q` to stop. About
2 minutes to the first quiet.

### All the real tests in one sitting

Double-click `Player.command` on the other Mac, then `RealTests.command` on this one. What it runs, what each step
settles and what needs you: [real-tests.md](real-tests.md).

To check the gain on and off with the phone propped where an ear would be, and nobody there:

```bash
python scripts/live_cancel.py --ears --unattended 30
```

It measures, cancels and prints how much quieter the phone hears it, within about two minutes.

For a noise that gets clearly quieter, play `buzz-150Hz` on the other computer
([below](#play-the-noise-from-another-computer)). What ear mode takes off a recording, and the most it could, without
any hardware: `python -m noise_cancelling.simulate_live_ears sounds/*.wav`.

The measurement is kept in `runs/ears_saved.json`, one for each pitch, and a run within a month starts cancelling
on it by itself after the speaker test. It notices a pitch not measured before or speakers that sound different
(lid, something beside the Mac), but not a noise source moved across the desk: if it is no quieter, or louder,
press `m` to measure anew.

Further out than the ears were measured it goes on while that still looks worth it, and says how far out you are
and what it guesses.

`b`, `l`, `r` aim at both ears, the left one or the right one, at any time. `c` measures what each ear gains, with
the phone held there again, on and off twice (half a minute an ear). Over minutes the quiet fades: `a` aims
again with the phone at one ear for a few seconds (the left, or the right after `r`). `m` measures the ears anew, needed after the Mac, the noise or the volume moved.
In the window this is **Live + ears**. Each run stays in `runs/live-ears/<time>/`.
If the Mac's sound stalls, the anti-tones go silent, the speaker test plays again and it carries on.

The phone page shows a marker at the bottom of the screen. With the screen facing the camera, the camera view draws
the phone and says how far its microphone is from each ear, also after each hold at an ear. Reload the phone page
once to get the marker. Its size on screen and the microphone's place are guesses (`see/phone_marker.py`): check the
distance against a ruler before trusting it.

The camera runs in a process of its own, so that it does not stall the sound; its log is in the run folder under
`camera/`. A stall during the holds redoes only that ear.
If the phone stops sending, live mode silences the anti-tone, says so and goes on when the phone is back. Starting
`web_phone.py` a second time leaves the running one alone (`--restart` replaces it).

The phone page sends its sound on as it hears it, which saves the upload of each ear's recording. After an
update of this, start `web_phone.py --restart` and reload the page on the phone. An older page or server still
works, a little slower.

To see how long the quiet holds with nobody there, leave the phone where it is:
`python scripts/live_cancel.py --ears --unattended 180`. It measures at that spot after 10 s and 180 s, aims again and measures once more.

## The iPhone as the Mac's microphone

macOS can use an iPhone as a microphone, so no page, server or certificate is needed. It is not yet tried on
hardware. First run the check, about 4 minutes: double-click `iPhoneCheck.command`, or run this (`--rehearse` runs it on a made-up iPhone, with no sound):

```bash
./.venv/bin/python scripts/iphone_mic_check.py
```

The iPhone: same Apple Account as the Mac, Wi-Fi and Bluetooth on, Continuity Camera on (Settings, General,
AirPlay & Continuity; on by default), locked and lying near the Mac. The first time, macOS asks whether the
Terminal may use the microphone. Leave both alone until it asks for the iPhone at your ear, then press Enter.

If it passes, `--phone-mic iPhone` uses it in place of the phone page, with `scripts/live_cancel.py` and the user
app. The camera cannot find an iPhone by the marker on the phone page then, so press Enter at each ear.

## Play the noise from another computer

On the other computer, with its speaker picked as the sound output:

```bash
python3 scripts/noise_player.py
```

A page plays the recorded hums in [sounds/](../sounds/README.md) or a steady tone with no gap.
A hum is spliced from its original into ten minutes that never repeat exactly (untick the box for the plain loop).
Nothing to install. On the Mac that cancels, run live mode without `--source-wav`.

## The same run in a window

```bash
./.venv/bin/python scripts/app_window.py
```

It sets up the phone as above, says when to hold it at which ear, shows the reduction at each ear, and after
the checks switches cancelling off and on. STOP (or Esc, or closing the window) ends it. Beside the steps it
draws what each speaker is playing and the hum at the phone, now and over the last minute. It runs `first_run.py
--no-camera --max-tones 1 --listen --listen-rounds 0`, with your options on top. `--ears` (or `--positions 5`)
turns the camera on and shows the ears it tracks. **Live mode** runs `live_cancel.py` instead (cancelling at the
phone, no calibration), with the same speaker and phone graphs. It cancels whatever steady tones it hears; test noises are
played from elsewhere.
`--practice` tries the window without sound or phone.
Without the cable, start `web_phone.py` ([below](#without-the-cable)) and tap **Start microphone** first:
the window then uses that phone and skips the USB setup.

Runs that need nobody, with the phone propped in one place: [unattended.md](unattended.md).

## Is there a hum it could reduce?

```bash
./.venv/bin/python scripts/hum_check.py
```

It listens for 20 seconds with the MacBook microphone, plays nothing and needs no phone, then says which tones
the app could reduce and roughly by how much. `--wav FILE` checks a recording instead. The window has the same
behind "Check for a hum".

## Find the hums at home

```bash
./.venv/bin/python scripts/hum_hunter.py
```

On the phone (same Wi-Fi as the Mac), scan the code, accept the warning about the certificate and tap **Start
listening**. Walk around: each steady tone has a bar that grows as you get closer to it. For the verdict, stand
where the hum bothers you, not right beside the machine, and hold still for 8 s:

**Hear before/after** beside a saved spot plays a simulation of ear mode on that recording, with a button for each
side. It takes a few seconds. Use headphones.

| Verdict | Means |
| --- | --- |
| Worth trying, clearly quieter or a bit quieter | the whole sound loses 3 or 1 dB(A) with each tone from 90 to 450 Hz taken down 10 dB |
| Worth trying, the steady hum fainter | a steady tone in that range stands 6 dB out of the noise; the rest stays |
| Maybe | a hum that wanders, or is between 450 and 900 Hz |
| Nothing to gain | no steady hum that stands out, or one the app cannot reach |
| Someone's talking | the sound from 300 to 3400 Hz comes and goes by more than 9 dB; no verdict, try again when quiet |

The verdicts are hopeful: the better following they partly rest on (`live_cancel.py --ears --continuous`) is off by
default. **Save spot** records the next 10 s. It plays nothing and leaves the Mac's microphone and volume alone.
Saved spots stay on the Mac in `home-recordings/` (not in git, not backed up). To try them without any hardware:

```bash
./.venv/bin/python -m noise_cancelling.simulate_live_ears home-recordings/*/*.wav
```

## Rehearsal before real runs

One command runs ear mode from start to finish with no hardware and no sound, in about a minute:

```bash
python -m pytest tests/rehearsal.py -n 4
```

It runs `live_cancel.py --ears` with the real camera process on a test video, the real phone server and a made-up
desk, and checks that it copes with the noise stopping, a lost recording, a wrong ear measurement and a second
`web_phone.py`. It needs `requirements.txt`, `requirements-dev.txt` and `requirements-camera.txt` (on Linux also
`libegl1` and `libgles2`). Not during a run on the Mac. It cannot tell how well the real Macs will cancel.

## Before every run

1. Connect the phone by USB. Only if a separate speaker plays the noise, pair it over Bluetooth (JBL Flip 6).
2. Run the setup. It sets the Mac's output and volume, opens the cable ports, starts the
   phone server and Metro, opens the app and checks the microphone:

```bash
python scripts/prepare_phone_testbed.py
```

Do not start a run unless it ends with `"ok": true`.

It sets the Mac's volume to 100. That is right for the quiet-room test and `run_quiet.py`. Before cancelling at
the ears (`first_run.py`, `run_ears.py`) start lower, by adding `--mac-output-volume 40`, and set it up again
to go louder. 40 is a cautious guess, not a measured value.

## Without the cable

The phone's browser can be the microphone, over the same Wi-Fi as the Mac. Nothing to install on the phone.
Tried on an Android phone with Firefox: at one spot it did as well as USB
([what is known](experiments/2026-12-26_10-35_current_understanding_wifi_and_100hz.md)).

```bash
pip install -r requirements.txt
```

```bash
python scripts/web_phone.py
```

Scan the code, accept the warning about the certificate, and tap **Start microphone**. Keep the page open
and the screen on. This much makes no sound; note what the phone says under "Sound processing".

Before a browser-microphone run, check the stream and set a low speaker volume:

```bash
python scripts/prepare_phone_testbed.py --wifi-phone --mac-output-volume 40
```

Wait for `"ok": true`. The browser mode keeps the existing phone server running.

To compare with USB (this plays test tones): without moving the Mac or the noise, do one run with
`python3 scripts/live_run.py` over the cable, then unplug, start `web_phone.py` again, and in another
terminal run:

```bash
python scripts/first_run.py --no-camera --debug --max-tones 1
```

Compare the two `summary.txt`. `web_phone.py` stops the USB phone server; run the setup again to go back.
What the cable is worth in simulation is in
[the note](experiments/2026-12-25_04-20_wifi_instead_of_usb.md).

## Cancel a noise

```bash
python scripts/make_hum_wav.py hum.wav
```

```bash
python scripts/run_quiet.py --source-wav hum.wav --source-peak 0.07 --max-tones 8 --hold-sec 60
```

To play a real recording instead of the made-up hum, first make a loop of it that joins up. It also says
which of its tones the app could reduce:

```bash
python scripts/make_hum_loop.py fridge.mp3 --out hum.wav
```

Leave out `--source-wav` to work on the noise already in the room. `--mode reuse` measures
the speaker path first; nothing may move after that. Each run writes `runs/quiet/<time>/report.json`.

Or use the window, which needs the same setup:

```bash
python scripts/run_gui.py
```

## When something is wrong

| Symptom | Do |
| --- | --- |
| The phone stops answering after a server restart | `adb shell am force-stop com.anonymous.phonenoisesource`, then run the setup again |
| The server is running from another checkout | `python scripts/prepare_phone_testbed.py --restart-phone-server` |
| The app code changed | `python scripts/reload_phone_testbed.py` |
| Exact `0.0 dB` readings | The microphone is probably not capturing. Restart the app |

## Checks before committing

Run the test files that touch the change, not the whole suite (see [AGENTS.md](../AGENTS.md#speed)):

```bash
python -m pytest tests/test_window.py   # the files for what you changed
```

```bash
tools/lint.sh
```

## Cancel at both ears

On hardware, only a tone the Mac played itself has been cancelled this way
([results](experiments/2026-12-24_20-05_first_cancelling_run.md)). What to reach next is in the
[roadmap](roadmap.md).

Read the notice at the top of [first-test.md](first-test.md) before playing this through real speakers.

Play a steady tone or hum on one speaker that stays put (`hum.wav` from above works), with no
second source of the same tones, set up the phone as above, and allow the terminal
to use the MacBook microphone.

```bash
python scripts/run_ears.py
```

It asks you to hold the phone at each ear once, then cancels with the phone put down, and asks
for each ear again to measure the result. If it says a reading is unsteady, hold still and
measure that ear again. If it says the noise rose and fell, look for a second source of the same
tone. The report is written to `runs/ears/`.

Leave the volume, the lid and the desk alone after the first test tones. While cancelling, the
anti-tone may stop for a second or two and come back: it is checking the speakers. If it says the
anti-tones are off, the speakers no longer sound as they did when calibrating, and they stay off:
run it again from the start.

Start with a low volume. Most of the checks have only been tried in simulation, and they do not notice
that your head or the noise has moved. If it gets louder at your ears, press Ctrl-C. What can still go wrong is
in [ADR 0007](adrs/0007-aim-with-the-mac-microphone.md#when-the-speakers-come-to-sound-different).

For the first test on real hardware use the [guided, recorded run](first-test.md) instead: the same
steps, checked one by one, with everything saved.
