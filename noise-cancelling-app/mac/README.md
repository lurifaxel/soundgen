# The Mac app

The native app of [docs/paths/mac-app.md](../docs/paths/mac-app.md): Swift, for people without Python.
The Python tools stay the lab: a change is tried there first and then ported.

| Folder | What |
| --- | --- |
| `Sources/CAudio` | the sound core in C (ring, tones, stall detection) and the Core Audio device |
| `Sources/QuietCore` | the always-on logic, ported file by file from `noise_cancelling/always_on/` |
| `Sources/quiet-replay` | runs scenarios on a made-up Mac and prints what the app did |

## Is it the same as the Python one?

    swift build -c release --package-path mac
    python mac/parity.py -- swift run -c release --package-path mac quiet-replay

Run it after a change to either side. It takes about 3 minutes, nearly all of it the Python.
On Linux, run the two Swift commands in the `swift:6.0-noble` Docker image.

Not ported yet: the sliders, the saved settings and the screens. Core Audio is only compiled, never run:
it needs a Mac ([real tests](../docs/real-tests.md)).
