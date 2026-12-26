"""Play a soft sound that makes a fan's rush less noticeable. No phone, no calibration. Start at `main`.

It listens to the room for a few seconds with the MacBook's microphone, shapes three sounds to what it
heard, closes the microphone and fades the first one in. From then on only the keys change the loudness.

    python -m noise_cancelling.masking.run          # or double-click Mask.command

The Mac is set to its own speakers at volume 40, and back to the volume it had on the way out. The room
is not recorded to disk, only its level in each band.
"""

from __future__ import annotations

import argparse
import json
import signal
import time
from pathlib import Path

import numpy as np

from noise_cancelling.masking.player import START_DB, Player
from noise_cancelling.masking.sounds import BANDS_HZ, RATE, make_sounds, pink_shape, room_shape
from noise_cancelling.play.keys import single_keys

APP = Path(__file__).resolve().parents[2]
VOLUME = 40
LISTEN_SEC, SETTLE_SEC = 5.0, 0.5
SILENCE_DB = -100  # a microphone this quiet is one the Mac has not allowed
KEYS = "1 / 2 / 3: that sound on or off    space: all off (again: back)    + / -: louder/softer    q: quit"


def heard_shape(recording: np.ndarray) -> np.ndarray:
    kept = recording[int(SETTLE_SEC * RATE):]
    if 20 * np.log10(np.std(kept) + 1e-12) < SILENCE_DB:
        print("The microphone heard nothing (System Settings, Privacy, Microphone, allow Terminal). "
              "Playing a general-purpose shape instead.")
        return pink_shape()
    return room_shape(kept)


def status(player: Player) -> str:
    """What is on now, and how loud."""
    sounds = "   ".join(f"{i + 1} {name}: {'ON ' if i in player.playing else 'off'}"
                        for i, name in enumerate(player.names))
    silent = "" if player.playing else "   ALL OFF"
    return f"{sounds}   loudness {player.level_db - START_DB:+.0f} dB{silent}"


def play(player: Player, stream, read) -> list[tuple[float, str]]:
    """Run the keys until q has faded out. Returns what was chosen and when."""
    started = time.monotonic()
    log = [(0.0, status(player))]
    print(KEYS)
    print(status(player), flush=True)
    with stream:
        while not player.silent:
            key = read()
            if key is not None and player.key(key) and not player.stopping:
                log.append((round(time.monotonic() - started, 1), status(player)))
                print(status(player), flush=True)
            time.sleep(0.05)
        time.sleep(0.2)  # let the last block out
    log.append((round(time.monotonic() - started, 1), "quit"))
    return log


def save(shape_db: np.ndarray, log: list, out: Path) -> Path:
    out.mkdir(parents=True, exist_ok=True)
    path = out / f"{time.strftime('%Y%m%d-%H%M%S')}.json"
    bands = {f"{hz:.0f}": round(float(db), 1) for hz, db in zip(BANDS_HZ, shape_db, strict=True)}
    path.write_text(json.dumps({"room_db_per_hz": bands, "choices": log}, indent=1), encoding="utf-8")
    return path


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--out", type=Path, default=APP / "runs" / "masking")
    args = parser.parse_args(argv)

    import sounddevice as sd  # only here, so that the sounds can be made and tested without PortAudio

    from noise_cancelling.play.devices import resolve_input_device, resolve_output_device
    from noise_cancelling.testbed.mac_audio import (
        ensure_macos_output_volume,
        get_macos_output_volume,
        route_macos_output,
    )

    microphone = resolve_input_device("MacBook Pro Microphone")
    speakers = resolve_output_device("MacBook Pro Speakers", role="masking")[0]
    route_macos_output()  # so that the volume keys act on these speakers, where SwitchAudioSource is there
    before = get_macos_output_volume().get("volume")
    print(f"Listening to the room for {LISTEN_SEC:.0f} seconds. Nothing plays yet...", flush=True)
    recording = sd.rec(int(LISTEN_SEC * RATE), samplerate=RATE, channels=1, device=microphone, blocking=True)[:, 0]
    shape = heard_shape(recording.astype(float))
    player = Player(make_sounds(shape))
    if not ensure_macos_output_volume(VOLUME).get("ok"):
        print(f"Nothing played: could not set the Mac's volume to {VOLUME}.")
        return 1
    for gone in (signal.SIGHUP, signal.SIGTERM):  # a closed window still gets the old volume back
        signal.signal(gone, signal.default_int_handler)
    stream = sd.OutputStream(device=speakers, channels=2, samplerate=RATE, dtype="float32", callback=player)
    try:
        with single_keys() as read:
            log = play(player, stream, read)
        print("saved in", save(shape, log, args.out))
    except KeyboardInterrupt:
        print("\nstopped")
    finally:
        if before is not None:
            ensure_macos_output_volume(before)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
