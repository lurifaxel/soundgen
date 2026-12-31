"""`live_cancel.py --ears` on the Mac: open the sound and the camera, run `live_ears.py`, keep what happened.

The sound is made and heard in Python, so other Python work in this process can make it stall. So threads
take turns often, no sound is recorded, the volume is asked for seldom, and the camera looks seldom and from a
process of its own (`see/apart.py`).

With `--unattended 180` nobody is needed: leave the phone where it is. It goes to "the ears" (that one spot,
aimed as one ear: two ears in one place cannot be told apart, and aiming at both then goes badly), measures
what is gained there after 10 s and again after the given time, aims again from where the phone lies, measures
once more, and stops. That shows the fade and whether aiming again takes it back.
"""

from __future__ import annotations

import sys
import time
from argparse import Namespace
from collections.abc import Callable
from datetime import UTC, datetime

import sounddevice as sd

from noise_cancelling import ear_session
from noise_cancelling.ear_rig import Rig
from noise_cancelling.extra_speaker import ExtraPlayer, ExtraRig
from noise_cancelling.first_run.recording import RecordingRig
from noise_cancelling.first_run.session_log import SessionLog
from noise_cancelling.live_ears import ASKED, NOW, LiveEars
from noise_cancelling.live_ears_beside import BesideEars, verdict
from noise_cancelling.live_ears_hands import show_large
from noise_cancelling.live_ears_raw import recorder
from noise_cancelling.live_ears_spots import SpotEars
from noise_cancelling.paths import APP_ROOT
from noise_cancelling.play.closing import close_or_exit
from noise_cancelling.play.devices import resolve_input_device
from noise_cancelling.play.keys import single_keys
from noise_cancelling.play.mac_audio import LARGE_BLOCK, LARGE_LATENCY_SEC, SAMPLE_RATE, MacAudio
from noise_cancelling.play.players import ToneSet
from noise_cancelling.predict_ears import connect_phone
from noise_cancelling.see.apart import WatchApart
from noise_cancelling.solve.continuous_follow import ContinuousFollower
from noise_cancelling.solve.phone_follow import PhoneFollower, wait_until_answering
from noise_cancelling.solve.steady_follow import LiveFollower

CAMERA_EVERY_SEC = 1 / 12  # faces looked for this often at most
SWITCH_SEC = 0.0005  # how long one thread may keep another waiting: the sound must not wait 5 ms at each turn
FAINTEST_TONE_DB = 35.0  # at the Mac: 450 Hz at 20 dB under was heard at the ear. The check there decides
VOLUME_EVERY_SEC = 10.0  # asking for the Mac's volume starts a program
PHONE_WAIT_SEC = 120.0  # with nobody there, a phone page not sending by then ends the run
EARS_VOLUME = 70  # of the Mac, at the ears: at 40 the speakers were often at their limit


class Unattended:
    """Types for a person who is not there: go to the ears, answer each question, check twice, stop."""

    def __init__(self, seconds: float, tell: Callable[[str], object] = print,
                 clock: Callable[[], float] = time.monotonic, first_sec: float = 10.0, once: bool = False) -> None:
        self.say, self.clock = tell, clock
        # When to do what, in seconds from when cancelling began.
        self.due = [(first_sec, "c"), (max(seconds, first_sec), "c"), (0.0, "a"), (0.0, "c")]
        if once:
            self.due = [(2.0, "c")]  # the check goes on following, so there is nothing to wait for
        self.lines = ["l", "e"]
        self.since: float | None = None  # when cancelling at the ears began

    def tell(self, words: str) -> None:
        if words.startswith(ASKED):
            self.lines.append("")  # answered here, so nobody is asked
            return
        self.say(words)
        if words.startswith(NOW + "at the ears") and self.since is None:
            self.since = self.clock()
        elif words.startswith(("could not", "the anti-tones are off")) or "Type e to measure" in words:
            self.lines = ["q"]

    def read(self) -> str | None:
        if self.lines:
            return self.lines.pop(0)
        if self.since is None:
            return None
        if not self.due:
            return "q"
        if self.clock() - self.since < self.due[0][0]:
            return None
        key = self.due.pop(0)[1]
        what = "checking" if key == "c" else "aiming again"
        self.say(f"{what} {self.clock() - self.since:.0f} s after cancelling began")
        return key


def run(args: Namespace) -> None:
    """`live_cancel.py --ears`: open the Mac's sound and camera, run, and keep what happened.

    The caller has set the volume and the sound output.
    """
    from noise_cancelling.phone.mac_mic import open_phone
    from noise_cancelling.play.devices import resolve_output_device
    from noise_cancelling.play.test_noise import TestNoise

    log = SessionLog.new(APP_ROOT / "runs" / "live-ears")
    print("This records sound, which may hold speech. It stays in", log.folder, flush=True)
    sys.setswitchinterval(SWITCH_SEC)
    mac = MacAudio(ToneSet(SAMPLE_RATE, args.max_tones))
    anti_device = resolve_output_device(args.speakers, role="anti")[0]
    stream = noise = head = session = None
    stopped = ""
    more: list = []
    try:
        # Much sound in hand, against stalls. Following many times a second gets nowhere with that delay.
        large = () if args.continuous or args.phone_by_noise else (LARGE_BLOCK, LARGE_LATENCY_SEC)
        stream = mac.open(resolve_input_device(args.microphone), anti_device, *large)
        noise = TestNoise(args, anti_device) if args.source_wav else None
        phone = open_phone(args.phone_mic, args.server_url, args.server_root)
        if not (args.no_camera or args.unattended or args.beside):
            head = _camera(log, args.lid_deg)
        settings = ear_session.parse_args([])
        settings.speakers, settings.microphone = args.speakers, args.microphone
        if args.beside:
            _connect_beside(args)
        stream.start()
        if noise:
            noise.stream.start()
        phone.prepare()
        if args.phone_by_noise or args.beside:
            wait_until_answering(phone, show_large)
        typing = _nobody_types(args)
        rig = Rig(mac, phone)
        rig.waits_until_heard = True
        rig.volume_check_sec = VOLUME_EVERY_SEC
        rig.tone_floor_db = FAINTEST_TONE_DB
        rig, more = _with_extra(rig, args.extra_speaker)
        with single_keys() as read:
            kind = BesideEars if args.beside else SpotEars if args.spots else LiveEars
            session = kind(RecordingRig(rig, log), phone, mac.player, args=settings,
                           positions=1 if args.unattended else args.positions, head=head,
                           max_tones=args.max_tones, voice=show_large,
                           start="phone" if args.unattended else "ears",
                           **{"read": read, **typing},
                           **_how_to_measure(args, bool(more), rig, phone, settings),
                           **_follower(args))
            session.takes, session.count = log.folder, args.spots
            session.extra = rig if more else None
            session.run()
    except KeyboardInterrupt:
        stopped = "interrupted"
    except (SystemExit, RuntimeError, OSError) as problem:
        stopped = str(problem)
        raise
    finally:
        result = _judge(args, log, session, stopped)
        _finish(args, log, session, [stream, noise and noise.stream, *more], [head], result)
    if result and not result[1]["passed"]:
        raise SystemExit(1)


def _connect_beside(args: Namespace) -> None:
    """Start the phone's page for `--beside` and wait for it, saying its address if no phone is there."""
    if args.phone_mic:
        return
    connect_phone(args.server_url, APP_ROOT / "runs" / "web_phone" / "server.log",
                  _give_up_after(PHONE_WAIT_SEC) if args.unattended else lambda: None)


def _nobody_types(args: Namespace) -> dict:
    """What `LiveEars` gets so that it runs with nobody there, or nothing."""
    if args.beside:
        if not args.unattended:
            return {}
        no_input = {} if sys.stdin.isatty() else {"read": lambda: None}  # no input at all would read as q
        return {"unattended": args.unattended, **no_input}
    if not args.unattended:
        return {}
    nobody = Unattended(args.unattended, once=args.one_check)
    return {"read": nobody.read, "tell": nobody.tell, "check_sides": ("left",)}  # there is one spot


def _judge(args: Namespace, log: SessionLog, session: LiveEars | None, stopped: str) -> tuple[str, dict] | None:
    """The verdict of a `--beside --yes` run, logged, or None for any other."""
    if not (args.beside and args.unattended):
        return None
    result = verdict(session, stopped)
    log.event("verdict", **result[1])
    return result


def _give_up_after(seconds: float) -> Callable[[], None]:
    """What `connect_phone` reads where nobody can type q."""
    until = time.monotonic() + seconds

    def read() -> None:
        if time.monotonic() > until:
            raise SystemExit(f"the phone's page did not send in {seconds:.0f} s. Is it open, with the microphone on?")

    return read


def _with_extra(rig, name: str) -> tuple:
    """With a third speaker named, the rig that plays it too, and its started stream.

    Only long holds measure it: the quick ways and the saved ears are for the Mac's two.
    """
    if not name:
        return rig, []
    from noise_cancelling.play.devices import resolve_output_device

    player = ExtraPlayer()
    stream = sd.OutputStream(device=resolve_output_device(name, role="extra")[0], channels=2,
                             samplerate=SAMPLE_RATE, dtype="float32", callback=player)
    stream.start()
    return ExtraRig(rig, player), [stream]


def _how_to_measure(args: Namespace, extra: bool, rig, phone, settings: Namespace) -> dict:
    """Which of the ways of measuring the ears `LiveEars` gets, and where it keeps them."""
    quick = not (args.holds or extra)
    return {"sweep": args.sweep and not extra,
            "take_raw": recorder(rig, phone, settings, args.pause) if quick else None,
            "store": None if args.unattended or extra or args.spots else APP_ROOT / "runs" / "ears_saved.json"}


def _finish(args: Namespace, log: SessionLog, session: LiveEars | None, streams: list, others: list,
            result: tuple[str, dict] | None = None) -> None:
    """Keep what happened, and only then close: stopping the sound can hang."""
    log.write("report.json", {"started_utc": datetime.now(UTC).isoformat(), "volume": args.volume,
                              "positions": args.positions, "source_wav": str(args.source_wav or ""),
                              "adaptive": args.adaptive, "continuous": args.continuous,
                              "phone_by_noise": args.phone_by_noise, "sweep": args.sweep,
                              "spots": args.spots, "beside": args.beside, "result": result and result[1],
                              "history": session.history if session else []})
    print("saved", log.folder / "report.json", flush=True)
    if result:
        print(result[0], flush=True)  # last but for closing, which can hang
    closers = [close for stream in streams if stream for close in (stream.stop, stream.close)]
    close_or_exit(*closers, *[other.close for other in others if other], log.close)


def _camera(log: SessionLog, lid_deg: float):
    try:
        return WatchApart(log.folder / "camera", lid_deg=lid_deg, every_sec=CAMERA_EVERY_SEC)
    except (RuntimeError, OSError) as problem:
        log.event("no_camera", why=str(problem))
        print(f"warning: no camera, so the aim will not follow your head: {problem}. "
              "For the camera: pip install -r requirements-camera.txt", flush=True)
        return None


def _follower(args) -> dict:
    """How the noise is followed at the ears, where not as `LiveEars` does by itself."""
    if args.phone_by_noise:
        return {"follower": PhoneFollower, "check_sides": ()}  # the phone is no longer at an ear to check with
    if args.continuous and not (args.adaptive or args.beside or args.spots or args.extra_speaker):
        return {"follower": ContinuousFollower}
    return {"follower": LiveFollower} if args.adaptive else {}
