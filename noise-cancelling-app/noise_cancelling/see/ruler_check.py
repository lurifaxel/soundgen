"""Check the camera against a ruler: keep your head still, slide the Mac a known distance, compare.

    python -m noise_cancelling.see.ruler_check

Judging how far your own head moved is guesswork, so the Mac moves instead. To the camera that is
the same thing, and a distance on the desk is easy to measure.

Before you start, put a long strip of tape on the desk along the Mac's front edge, and mark it
10 cm to each side of the Mac's left corner. Mark 10 cm towards you and 10 cm away from you too.
Slide the Mac by its base, keep its front edge parallel to the tape so that it does not turn, and
do not touch the lid.

Nothing about the Mac or the person has to be measured first. The slides towards and away from you
are level, so they show how the camera is tilted (how far the lid is open), and all the slides show
how large the camera takes your movements to be. Neither needs to be right for the guided run to
follow your head, as long as they stay the same within a run; how much is left over after allowing
for both is what counts.

Each run is saved on this Mac in `runs/ruler/<time>/`, as it goes: the face points of every frame
and each step's result. With `--save-video` the picture is kept too, which shows you.
See `check_record.py`.
"""

from __future__ import annotations

import argparse
import contextlib
import math
import threading
from collections.abc import Callable, Iterable

import numpy as np

from noise_cancelling.listen.levels import level_dbfs
from noise_cancelling.paths import APP_ROOT
from noise_cancelling.see.camera import Camera, Mount
from noise_cancelling.see.check_record import CheckRecord
from noise_cancelling.see.debug_view import DebugView
from noise_cancelling.see.detect import FaceFinder
from noise_cancelling.see.pose import Viewer, find_ears
from noise_cancelling.see.track import MAX_MISFIT_PX

FRAMES = 15
TRIES = 150  # frames to look at before giving up on a face
# Where to slide the Mac, and how the head then has moved as the Mac sees it: x right, y towards the
# screen, z up. The Mac going left is the head going right.
STEPS = (
    ("10 cm to your LEFT", (0.10, 0.0, 0.0)),
    ("10 cm to your RIGHT of where it started", (-0.10, 0.0, 0.0)),
    ("back to the start, then 10 cm TOWARDS you", (0.0, 0.10, 0.0)),
    ("10 cm AWAY from you, counted from the start", (0.0, -0.10, 0.0)),
    ("back to the start", (0.0, 0.0, 0.0)),
)
LEAST_SIZE = 0.3  # moves seen at less than this share of the slides mean the check went wrong
HELD_STILL_CM = 2.0  # seen back at the start: more than this and the head moved during the check


def main() -> None:
    args = parse_args()
    import cv2

    video = cv2.VideoCapture(args.camera)
    if not video.isOpened():
        raise SystemExit(f"cannot open camera {args.camera}")
    size = (int(video.get(cv2.CAP_PROP_FRAME_WIDTH)), int(video.get(cv2.CAP_PROP_FRAME_HEIGHT)))
    viewer = Viewer(Camera.from_field_of_view(*size, args.hfov_deg), Mount(args.lid_deg))
    finder = FaceFinder()
    view = DebugView() if args.debug else None
    setup = {"camera": args.camera, "frame": size, "hfov_deg": args.hfov_deg, "lid_deg": args.lid_deg}
    record = CheckRecord(APP_ROOT / "runs" / "ruler", setup, video=args.save_video)
    print("saving in", record.folder, flush=True)
    try:
        with _mic_level(view):
            results = _check_with_camera(video, finder, viewer, view, record)
        tilt_deg, size = fit_tilt_and_size(results)
        record.report(steps=results, lid_seen_deg=round(args.lid_deg + tilt_deg, 1), size_seen=round(size, 3))
    finally:
        record.close()
        finder.close()
        video.release()
        if view is not None:
            view.close()
    print("saved in", record.folder)


def _check_with_camera(video, finder: FaceFinder, viewer: Viewer, view: DebugView | None,
                       record: CheckRecord) -> list[dict]:
    start: list[np.ndarray] = []  # where the ears were first, for the debug view
    see = _seeing(video, finder, viewer, view, start, record)

    def frames() -> Iterable[np.ndarray | None]:
        for _ in range(5):
            video.grab()  # drop frames that waited while the user moved
        while True:
            ok, pixels = see()
            if not ok:
                return
            yield pixels

    def look_now() -> np.ndarray:
        ears = look(frames(), viewer)
        if not start:
            start.append(ears)
            record.report(start_m=np.round(ears, 4).tolist())
        return ears

    def ask(words: str) -> None:
        record.doing = words
        ask_while_showing(words, see)  # frames are taken all along, not only when a step is measured

    return check(look_now, ask=ask, save=lambda results: record.report(steps=results))


def _seeing(video, finder: FaceFinder, viewer: Viewer, view: DebugView | None,
            start: list[np.ndarray], record: CheckRecord) -> Callable[[], tuple[bool, np.ndarray | None]]:
    """Read one frame, find the face in it, save it and show it in the debug view."""
    import cv2

    clock = iter(range(0, 10**9, 33))

    def see() -> tuple[bool, np.ndarray | None]:
        ok, frame = video.read()
        if not ok:
            return False, None
        pixels = finder.find(cv2.cvtColor(frame, cv2.COLOR_BGR2RGB), next(clock))
        record.frame(frame, pixels)
        if view is not None:
            moved = None
            if start and pixels is not None:
                moved = find_ears(pixels, viewer).center() - start[0].mean(axis=0)
            view.update(frame, pixels, viewer, moved)
        return True, pixels

    return see


@contextlib.contextmanager
def _mic_level(view: DebugView | None):
    """Show the MacBook microphone's level in the debug view, when there is one and it can be opened."""
    stream = None
    if view is not None:
        latest = {"MacBook microphone": None}

        def heard(samples: np.ndarray, *_: object) -> None:
            latest["MacBook microphone"] = level_dbfs(samples[:, 0])

        try:
            import sounddevice as sd

            stream = sd.InputStream(channels=1, callback=heard)
            stream.start()
            view.sound = lambda: dict(latest)
        except (OSError, RuntimeError, ValueError, ImportError, sd.PortAudioError) as problem:
            print(f"no sound level in the debug view ({problem})", flush=True)
    try:
        yield
    finally:
        if stream is not None:
            stream.close()


def ask_while_showing(words: str, see: Callable[[], object], ask: Callable[[str], object] = input) -> None:
    """Wait for Enter, and keep looking meanwhile, for the record and the debug view."""
    waiting = threading.Thread(target=ask, args=(words,), daemon=True)
    waiting.start()
    while waiting.is_alive():
        see()


def check(look_now: Callable[[], np.ndarray], ask: Callable[[str], object] = input,
          tell: Callable[[str], object] = print,
          save: Callable[[list], object] = lambda results: None) -> list[dict[str, object]]:
    """Walk through the steps. `look_now` gives where the ears are (2x3, metres)."""
    ask("Sit as you normally do, face the screen and press Enter. Then keep your head still to the end "
        "(rest your chin on your hands).")
    start = look_now()
    results = []
    for words, wanted in STEPS:
        ask(f"Slide the Mac {words}. Keep your head still and press Enter.")
        moved = (look_now() - start).mean(axis=0)
        off_cm = float(np.linalg.norm(moved - wanted)) * 100.0
        tell(f"  camera saw {_words(moved)}; off by {off_cm:.1f} cm")
        results.append({"asked": words, "asked_m": list(wanted), "seen_m": np.round(moved, 4).tolist(),
                        "off_cm": round(off_cm, 1)})
        save(results)
    tilt_deg, size = fit_tilt_and_size(results)
    if size < LEAST_SIZE:
        tell("The camera saw hardly any movement, or movement the wrong way, so nothing can be worked out. Slide "
             "the Mac to the marks and run the check again.")
        return results
    worst = 0.0
    for result in results:
        left_over = np.array(result["seen_m"]) - size * _tilted(result["asked_m"], tilt_deg)
        result["fitted_off_cm"] = round(float(np.linalg.norm(left_over)) / size * 100.0, 1)
        worst = max(worst, result["fitted_off_cm"])
    tell(f"The camera is tilted {tilt_deg:+.0f} degrees from what was assumed and sees moves at {size:.0%} of their "
         f"size. Allowing for both, it is off by at most {worst:.1f} cm.")
    if results[-1]["off_cm"] > HELD_STILL_CM:  # the last step is back at the start
        tell("The Mac is back where it started but the camera does not see you there, so your head moved "
             "(or the Mac turned). Run the check again.")
    return results


def fit_tilt_and_size(results: list[dict]) -> tuple[float, float]:
    """The tilt about the left-right axis, and the factor on every distance, that best explain what was seen."""
    asked = np.array([result["asked_m"] for result in results])
    seen = np.array([result["seen_m"] for result in results])
    towards = asked[:, 1]
    tilt_deg = math.degrees(math.atan2(float(seen[:, 2] @ towards), float(seen[:, 1] @ towards)))
    turned = np.array([_tilted(step, tilt_deg) for step in asked])
    return tilt_deg, float(np.sum(seen * turned) / np.sum(turned**2))


def _tilted(movement: list[float] | np.ndarray, tilt_deg: float) -> np.ndarray:
    """A movement as a camera tilted by `tilt_deg` reports it: forward turns partly into up."""
    x, y, z = movement
    angle = math.radians(tilt_deg)
    return np.array([x, y * math.cos(angle) - z * math.sin(angle), y * math.sin(angle) + z * math.cos(angle)])


def look(points: Iterable[np.ndarray | None], viewer: Viewer) -> np.ndarray:
    """The median ear positions over the next frames with a face."""
    seen = []
    for count, pixels in enumerate(points):
        ears = None if pixels is None else find_ears(pixels, viewer)
        if ears is not None and ears.misfit_px <= MAX_MISFIT_PX:
            seen.append((ears.left, ears.right))
        if len(seen) == FRAMES:
            return np.median(seen, axis=0)
        if count >= TRIES:
            break
    raise SystemExit("no face seen: check the light and that you face the camera")


def _words(moved: np.ndarray) -> str:
    x, y, z = moved * 100.0
    return f"{x:+.1f} cm right, {y:+.1f} cm towards the screen, {z:+.1f} cm up"


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--camera", type=int, default=0)
    parser.add_argument("--lid-deg", type=float, default=110.0, help="how far the lid is open; 90 is upright")
    parser.add_argument("--save-video", action="store_true", help="also keep the camera's video, which shows you")
    parser.add_argument("--debug", action="store_true", help="show in the browser what the camera sees")
    parser.add_argument("--hfov-deg", type=float, default=65.0, help="the camera's horizontal field of view")
    return parser.parse_args()


if __name__ == "__main__":
    main()
