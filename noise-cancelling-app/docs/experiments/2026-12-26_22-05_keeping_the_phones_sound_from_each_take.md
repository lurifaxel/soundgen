# Keeping the phone's sound from each take (no run)

Ear mode and the one-button mode dropped the phone's sound once it was solved, so a poor fit could not be looked at
again. Each take is now written to `takes/take-<ms>.npz` in the run's folder (`runs/live-ears/...`, `runs/user/...`):
the sound, when the speakers switched and to what, the silent readings at the Mac and the tones. `raw hold` in the
history also notes the level in silence. To replay: `load_take` and `ear_from` in `live_ears_raw.py`.

The sound may hold speech. It stays in `runs/`, which is not in git. Writing it takes milliseconds.
