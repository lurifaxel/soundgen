# The Mac app

The native app of [docs/paths/mac-app.md](../docs/paths/mac-app.md): Swift, for people without Python.
The Python tools stay the lab: a change is tried there first and then ported.

| Folder | What |
| --- | --- |
| `Sources/CAudio` | the sound core in C (ring, tones, stall detection) and the Core Audio device |
| `Sources/QuietCore` | the always-on logic, ported file by file from `noise_cancelling/always_on/` |
| `Sources/quiet-replay` | runs scenarios on a made-up Mac and prints what the app did |
| `Sources/Quiet`, `app/` | the sandboxed app: window, menu bar icon, engine |

## Try it on a Mac

    mac/build_app.sh && open mac/build/Quiet.app      # or double-click MacApp.command

It turns the Mac down to 70 % and never up. `.../Quiet.app/Contents/MacOS/Quiet --unattended 60` runs it for a
minute with no window and prints what it says; `--self-test` checks it without a sound.

## Is it the same as the Python one?

    swift build -c release --package-path mac
    python mac/parity.py -- swift run -c release --package-path mac quiet-replay

Run it after a change to either side. It takes about 3 minutes, nearly all of it the Python.
On Linux, run the two Swift commands in the `swift:6.0-noble` Docker image.

`quiet-replay --beside` measures beside a made-up head with a made-up phone and fails if that does not leave the
phone's spot quieter. `mac/phone_check.sh` links the built app to a browser posing as the phone.

With the switch on, the camera (Apple's Vision) makes it go quiet when nobody is at the desk; off until chosen.

For a hum above 200 Hz there is also "Follow my ears", after the phone step and with the camera on: you hold the
phone at each ear while moving your head as asked, and the speakers then follow (`QuietCore/Follow.swift`; the
head is found by `Quiet/FaceMesh.swift`, MediaPipe's model run by Core ML;
`quiet-replay --follow` checks it on made-up input). On a real MacBook Pro the app has passed its unattended
check once ([note](../docs/experiments/2026-12-31_20-32_one_sitting_of_real_tests.md)); the screens have not been
seen by anyone ([real tests](../docs/real-tests.md)).
