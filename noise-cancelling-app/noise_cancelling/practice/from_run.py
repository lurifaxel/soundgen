"""What a saved run measured, and the practice desk set up with it. Start at `read_run` and `predict`.

`read_run` takes only `events.jsonl`, and `report.json` when the run got far enough to write one, so a
run that was stopped half way can be read too. `predict` puts the loudest tone's measurements on the
practice desk and runs the whole session there, each time in a process of its own.
"""

from __future__ import annotations

import json
import multiprocessing
import tempfile
from dataclasses import dataclass, field
from pathlib import Path

import numpy as np

from noise_cancelling.ear_session import parse_args as ear_args
from noise_cancelling.first_run.holds import holds
from noise_cancelling.first_run.session_log import decode, read_events
from noise_cancelling.solve.ear_aim import EarResponse, Readings, Reference, measure_ear

SIDES = ("left", "right")
PASSING = 0.3  # the most a hold may leave unexplained, as a share of what its test tones added
QUIET_UNSTEADY = 0.003  # a phone with next to no noise of its own


@dataclass
class Hold:
    """The best hold of one ear: what it measured and how rough it was, for the loudest tone."""

    ear: EarResponse
    misfit: float
    added: float  # what the test tones added at the phone, per reading
    unexplained: float  # what no fit explains, per reading
    volume: int | None
    tries: int


@dataclass
class Run:
    folder: Path
    report: dict
    options: list[str]
    hz: float | None = None
    noise: float | None = None  # amplitude of the loudest tone at the MacBook microphone
    tones: int = 0
    tone: int = 0  # the loudest, the one on the desk
    speakers: np.ndarray | None = None  # MacBook microphone's paths of the loudest tone
    holds: dict[str, Hold] = field(default_factory=dict)
    probe: float | None = None  # the test tones' level in the holds
    stalls: int = 0
    volumes: list[int] = field(default_factory=list)  # the Mac's volume as it changed
    problems: list[str] = field(default_factory=list)

    @property
    def measured_db(self) -> dict[str, float]:
        return {ear["side"]: ear["reduction_db"] for ear in self.report.get("ears", [])}

    @property
    def desk_tone_db(self) -> dict[str, float]:
        """What the tone on the desk got: with several, the overall figure is not comparable."""
        found = {ear["side"]: ear.get("tones_db") for ear in self.report.get("ears", [])}
        return {side: found[side][self.tone] if self.tones > 1 and found[side] else db
                for side, db in self.measured_db.items()}

    @property
    def settings(self):
        return ear_args(self.options)


def read_run(folder: Path) -> Run:
    saved = folder / "report.json"
    report = decode(json.loads(saved.read_text())) if saved.exists() else {}
    events = list(read_events(folder))
    logged = next((e for e in events if e["kind"] == "settings"), {})
    run = Run(folder, report, list(logged.get("ear_args", [])))
    for event in events:
        _note(run, event)
    run.tone = _loudest(run)
    _read_holds(run, run.tone)
    return run


def _note(run: Run, event: dict) -> None:
    kind = event["kind"]
    if kind == "find_tones" and event.get("found"):
        run.hz, run.tones = float(event["found"][0]), len(event["found"])
    elif kind == "audio_status":
        run.stalls += 1
    elif kind == "volume" and event.get("percent") is not None:
        run.volumes.append(int(event["percent"]))
    elif kind == "turn_up" and event.get("turned"):
        run.volumes.append(int(event["turned"][1]))
    elif kind in ("problem", "spoiled", "runaway"):
        run.problems.append(str(event.get("problem", kind)))


def _loudest(run: Run) -> int:
    """Which tone the desk gets, and its level and speaker paths as far as the report has them."""
    noise = np.abs(np.asarray(run.report.get("mac_noise", [])))
    if not noise.size:
        return 0
    tone = int(np.argmax(noise))
    run.noise = float(noise[tone])
    frequencies = run.report.get("frequencies_hz", [])
    if frequencies:
        run.hz, run.tones = float(frequencies[tone]), len(frequencies)
    if run.report.get("speakers"):
        run.speakers = np.asarray(run.report["speakers"][tone]["paths"])
    return tone


def _read_holds(run: Run, tone: int) -> None:
    tries = dict.fromkeys(SIDES, 0)
    for found in holds(run.folder):
        side = found["side"]
        if side not in tries:
            continue
        tries[side] += 1
        windows = decode(found["windows"])
        commands = windows["commands"][:, tone]
        reference = Reference(decode(found["speakers"])[tone], 0.0)
        phone = Readings(np.asarray(windows["times"]), windows["phone"][:, tone], commands)
        at_mac = windows["mac"][:, tone]
        run.probe = float(np.abs(windows["commands"]).max())
        ear = measure_ear(phone, at_mac, reference)
        added = float(np.sqrt(np.mean(np.abs(commands[np.any(commands != 0, axis=1)] @ ear.paths) ** 2)))
        hold = Hold(ear, ear.misfit, added, ear.misfit * added, found["volume"], tries[side])
        best = run.holds.get(side)
        if best is None or best.misfit > PASSING or hold.misfit <= PASSING:  # a later passing hold replaces
            run.holds[side] = hold
        run.holds[side].tries = tries[side]
        if run.speakers is None:
            run.speakers = reference.paths
        if run.noise is None:
            run.noise = float(np.median(np.abs(at_mac - commands @ reference.paths)))


def desk_values(run: Run, *, quiet_phone: bool = False, stronger: float = 1.0) -> dict | None:
    """What the desk needs, or None if the run never measured an ear. A missing ear copies the other."""
    if not run.holds or run.speakers is None or run.hz is None or not run.noise:
        return None
    heard = {side: run.holds.get(side) or next(iter(run.holds.values())) for side in SIDES}
    # The desk redraws the noise at an ear each second by `unsteady` times a two-part arrow, so its usual
    # size is `unsteady * sqrt(2)` of the noise there.
    shares = [h.unexplained / (abs(h.ear.noise) * run.noise * np.sqrt(2.0)) for h in heard.values()]
    return {"hz": run.hz, "noise": run.noise,
            "unsteady": QUIET_UNSTEADY if quiet_phone else float(np.clip(np.median(shares), QUIET_UNSTEADY, 0.3)),
            "speakers": _polar(run.speakers),
            "ears": {side: (_polar(h.ear.paths * stronger), _pair(h.ear.noise)) for side, h in heard.items()}}


def _pair(value: complex) -> tuple[float, float]:
    return float(abs(value)), float(np.degrees(np.angle(value)))


def _polar(values: np.ndarray) -> tuple:
    return tuple(_pair(v) for v in values)


def desk_options(run: Run) -> tuple[str, ...]:
    settings = run.settings
    return ("--max-tones", "1", "--probe-amplitude", str(run.probe or settings.probe_amplitude),
            "--max-anti-amplitude", str(settings.max_anti_amplitude), "--max-volume", "40")


def predict(run: Run, variants: dict[str, dict], seeds: int = 3) -> dict[str, list[dict]]:
    """For each variant of `desk_values`, one practice result per seed."""
    jobs = [(name, values, desk_options(run), seed) for name, values in variants.items()
            for seed in range(1, seeds + 1)]
    context = multiprocessing.get_context("spawn")
    with context.Pool(min(4, len(jobs)), maxtasksperchild=1) as pool:
        done = pool.map(_on_desk, jobs, chunksize=1)
    return {name: [result for (mine, *_), result in zip(jobs, done, strict=True) if mine == name]
            for name in variants}


def _on_desk(job: tuple) -> dict:
    """In a process of its own: the desk's measurements and the hardware are replaced for good."""
    from noise_cancelling.practice import measured, world
    from noise_cancelling.practice.run import run_scenario
    from noise_cancelling.practice.scenarios import SCENARIOS, Scenario

    _, values, options, seed = job
    measured.HUM_HZ, measured.HUM_AT_MAC = values["hz"], values["noise"]
    measured.MAC_PATHS = {40: values["speakers"], 41: values["speakers"]}  # the same at any volume
    for side, (paths, noise) in values["ears"].items():
        measured.EARS_TONIGHT[side] = {40: paths, 41: paths}
        measured.EAR_NOISE[side] = noise
    world.UNSTEADY = values["unsteady"]
    SCENARIOS["from-run"] = Scenario("the room of a saved run", ears="tonight", options=options, retries=3)
    with tempfile.TemporaryDirectory(prefix="from-run-") as out:
        return run_scenario("from-run", Path(out), seed=seed, references=Path(out) / "none")
