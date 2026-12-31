# The native Mac app

The plan for the app axel asked for (2026-12-31). **Nothing is built yet:** building starts when the optimizing
axel asked for first has landed. There is no paid Apple Developer account yet (axel, 2026-12-31).

## Decisions

| Question | Plan |
| --- | --- |
| Rewrite or wrap? | A Swift app (SwiftUI) for everything the user sees. The hum logic stays Python, bundled inside the app. |
| Who plays and records? | One small C library on Core Audio, used by Python and later by any low-delay path. **Proposed**, to be agreed with the fridge and fan noise work. |
| Who is it for first? | axel's own MacBooks. Signing for others is a later step. |
| First version | Always-on and its sliders. No phone, no camera. |

Why not rewrite in Swift: the hum logic is still changing, and its simulations and rehearsals are what let us test
without a person. A second copy in Swift would drift from the tested one. Always-on can live with delay (it already
asks for a 0.25 s buffer), so Python costs it nothing there.

## What the user sees

1. Opens **Quiet**. One line says what it does: low, steady hums, on the Mac's own speakers.
2. macOS asks for the microphone. The line under it: "Sound is used on this Mac only. Nothing is uploaded."
   If refused: a screen with a button to the Microphone page in System Settings.
3. **Listening.** "A new hum takes about 20 seconds."
4. It finds one: "You will hear the hum swell and dip" while each speaker is tried.
5. It plays softly and asks **Is it quieter?** Yes plays it at full strength. No tries something else.
6. Done. The window can be closed. A menu bar icon shows the state and has On/Off, Sliders and Quit.
   The setting is kept, so the next start is faster.

Always said plainly: when there is no hum it can help with ("I can't help with rushing air, voices or music"),
and when headphones or another output is selected. No decibel figure: nothing measures the ears.

## Kept in Python, written natively

| Kept, bundled as it is | Written natively |
| --- | --- |
| `always_on/` (find, test speakers, play, follow, runaway stop) | Window, menu bar icon, sliders |
| `listen/`, `solve/start_guess.py` and `mac_profiles.json`, saved settings | Microphone permission |
| The screens in `user_mode/always_screen.py`, sent as the same `ui` lines | Finding the built-in speakers and microphone, setting the volume |
| Later: ear mode, phone page, camera | The audio library |

Swift starts the Python side as a child process and talks to it as `user_mode/window.py` does today: JSON
screens out, one-letter commands in. The Tk window is not shipped.

To change on the way in:

- `testbed/mac_audio.py` needs `osascript` and the Homebrew tool `SwitchAudioSource`. Core Audio replaces both.
- The device names are fixed to "MacBook Pro Speakers" and "MacBook Pro Microphone". Pick the built-in devices
  by their type instead, so a MacBook Air works.
- Settings and reports go to `~/Library/Application Support/Quiet/`, not `runs/` inside the code.

**Safety, unchanged:** the volume limit (never turned up, stop if it cannot be turned down), the runaway stop, and
silence when the window side dies. The audio library also enforces a ceiling on its own output, so a stuck Python
process cannot leave something loud playing.

## Packaging and signing

- `Quiet.app` holds the Swift binary, the audio library, a relocatable Python
  ([python-build-standalone](https://github.com/astral-sh/python-build-standalone)) with numpy, scipy,
  sounddevice and segno, and `noise_cancelling/`. No Homebrew, no terminal. The camera's opencv and mediapipe wait
  for the camera.
- `Info.plist`: `NSMicrophoneUsageDescription`. Signing includes `com.apple.security.device.audio-input`.
  No App Store sandbox.
- One script builds it. Sign with the same certificate every time (a free "Apple Development" one, or a
  self-signed one), not ad hoc: an ad-hoc signature changes with each build, and
  [macOS then asks for permissions again](https://developer.apple.com/forums/thread/819406).
- An app built on the same Mac opens normally. One downloaded to another Mac is blocked until
  [Open Anyway in Privacy & Security](https://support.apple.com/guide/mac-help/open-a-mac-app-from-an-unidentified-developer-mh40616/mac).
- Later, with a paid account: Developer ID signing, the hardened runtime and notarization, as extra steps in the
  same script. Every binary inside, Python's libraries included, has to be signed.

## Testing without axel

| Level | What it shows | Needs |
| --- | --- | --- |
| The existing always-on rehearsals on a made-up Mac | The hum logic still works | Nothing |
| Audio library with a made-up device | Gliding, ring buffer, ceiling, same results as `MacAudio` | Nothing |
| The bundled Python run on the made-up Mac, from inside the built app | Nothing is missing from the bundle | A Mac, silent |
| A GitHub macOS runner builds the app and runs the silent checks | It compiles from a clean checkout | A workflow |
| App started unattended (`--seconds`, `--expect`) with the other Mac playing a hum; read `report.json` PASS/FAIL | It works on the real Macs | Both Macs, when the hardware is back |

Only then: axel opens it, answers the permission question, and says whether it got quieter.

Unchecked: whether macOS gives the Python child the app's microphone permission. It should, as the app is what
started it, but [it has not always done so for other permissions](https://developer.apple.com/forums/thread/805245).
This is the first thing to try when building starts; if it fails, Swift records and hands the sound to Python.

## Order of building

1. Empty app that asks for the microphone and runs a bundled Python that reads it (the unchecked point above).
2. Audio library; `MacAudio` uses it; rehearsals pass.
3. Screens, menu bar icon, sliders.
4. Build script, silent checks, then the unattended run on the Macs.
5. Phone and camera modes.

## What it will not do yet

Always-on only plays against hums from 90 to 160 Hz, and it is
[not yet shown that a person at the computer hears less noise](../../README.md#status). The app makes the current
result easy to use; it does not make it stronger.
