# Runbook

Run commands from `noise-cancelling-app/`. For what the code does, see
[architecture.md](architecture.md).

## Once

- Python: `python -m venv .venv`, `source .venv/bin/activate`,
  `pip install -r requirements.txt -r requirements-dev.txt`
- Mac tools: `brew install switchaudio-osx`, and the Android SDK platform tools (`adb`)
- Phone: Node `22.13.0` or another supported version, USB debugging on, and the app installed
  as a development build. See [the app's README](../mobile/phone-noise-source/README.md).

## Before every run

1. Connect the phone by USB and pair the noise speaker (JBL Flip 6) over Bluetooth.
2. Run the setup. It sets the Mac's output and volume, opens the cable ports, starts the
   phone server and Metro, opens the app and checks the microphone:

```bash
python scripts/prepare_phone_testbed.py
```

Do not start a run unless it ends with `"ok": true`.

## Cancel a noise

```bash
python scripts/make_hum_wav.py hum.wav
```

```bash
python scripts/run_quiet.py --source-wav hum.wav --source-peak 0.07 --max-tones 8 --hold-sec 60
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

```bash
python -m pytest
```

```bash
tools/lint.sh
```

## Cancel at both ears (not yet tried on hardware)

**Do not run `run_ears.py` on real speakers yet.** See the notice at the top of [first-test.md](first-test.md).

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

Start with a low volume. The checks have only been tried in simulation, and they do not notice
that your head or the noise has moved. If it gets louder at your ears, press Ctrl-C. What can still go wrong is
in [ADR 0007](adrs/0007-aim-with-the-mac-microphone.md#when-the-speakers-come-to-sound-different).

For the first test on real hardware use the [guided, recorded run](first-test.md) instead: the same
steps, checked one by one, with everything saved.
