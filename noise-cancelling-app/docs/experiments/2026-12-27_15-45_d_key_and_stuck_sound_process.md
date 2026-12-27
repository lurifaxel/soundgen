# D in the window, and a sound process that would not end

Written afterwards, from axel's Terminal output and a stack sample of the Mac.

**What happened.** In `quiet.py --by-ear`, axel pressed D and took the app to have crashed, then pressed Ctrl+C.
The prompt came back but the sound process stayed. There was no traceback.

**Sound process (cause seen in the stack).** The main thread was in Python's shutdown, `Pa_Terminate`, waiting for
a Core Audio lock in `AudioDeviceStop`; one IO thread waited in PortAudio's start/stop callback, another still ran
the audio callback. A deadlock in closing, after `close_or_exit` had already returned.

**D (not reproduced).** The same window with a stand-in for the sound side, on axel's Mac (main 623ac87, Tk 8.6):
D widened it to 1100x660, it kept running and closed with exit 0. The view still said it was waiting for the
camera, and a `--by-ear` run has no camera, so it would have waited for ever. That is the likely reading, not a
confirmed one.

**Changed.**
- The sound side hushes its output at once on Ctrl+C or when the window is gone, ends within 4 s, and always
  leaves with `os._exit`, so PortAudio's shutdown never runs (`user_mode/leaving.py`).
- Without a camera the view says so. Window errors, D and closing are written to `runs/user/app.log`, a crash
  leaves its stack there, and `kill -USR1 <pid>` makes a stuck window write where it is.

**Checked in the container, with no sound:** a child whose parent died was hushed within 1.6 s and was gone
although its closing hung. Not yet seen on the Mac with real streams.
