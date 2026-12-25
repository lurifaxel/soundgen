"""What limited a saved run, and the one next thing to try. Start at `review`.

The run's measurements go on the practice desk (`from_run`), which is run three ways: as measured, with
a phone that hears no noise of its own, and with speakers twice as strong. What the desk has no way to
hold, such as a bumped phone, shows as a gap between it and the run, and is reported as such.
"""

from __future__ import annotations

from dataclasses import dataclass, field

import numpy as np

from noise_cancelling.first_run.outlook import GOAL_DB, MUCH, expected_db
from noise_cancelling.practice.from_run import PASSING, SIDES, Run, desk_values, predict

LIVE_RUN = "python3 scripts/live_run.py"
ROUGH = "Faint test tones, a moving phone and other sounds in the room all leave the same kind of rough reading."
FAR_BELOW = 6.0  # dB under the desk that the measurements cannot explain
PATHS_CHANGED, NOISE_CHANGED, HEAD_MOVED_M = 0.1, 0.2, 0.03


@dataclass
class Verdict:
    limited: list[str]
    next_step: str
    command: str = LIVE_RUN
    unsure: list[str] = field(default_factory=list)


def review(run: Run, seeds: int = 3) -> str:
    ceiling = _ceiling(run)
    desk = _desk(run, seeds)
    return _words(run, ceiling, desk, diagnose(run, ceiling, desk))


def _ceiling(run: Run) -> dict[str, float]:
    """What each ear could get if every reading was right."""
    if not run.holds or not run.noise:
        return {}
    limit = run.settings.max_anti_amplitude
    found = [run.holds.get(side) or next(iter(run.holds.values())) for side in SIDES]
    both = expected_db([[hold.ear] for hold in found], np.array([run.noise]), limit)
    return {side: db for side, db in zip(SIDES, both, strict=True) if side in run.holds}


def _desk(run: Run, seeds: int) -> dict:
    """For each variant and ear: the median, lowest and highest dB the desk's phone reads."""
    variants = {"as measured": desk_values(run), "quiet phone": desk_values(run, quiet_phone=True),
                "speakers twice as strong": desk_values(run, stronger=2.0)}
    if "quick" in run.report or variants["as measured"] is None:
        return {}
    found = {}
    for name, results in predict(run, variants, seeds).items():
        found[name] = {}
        for side in run.holds:
            db = [r["app_db"][side] for r in results if side in r["app_db"]]
            if db:
                found[name][side] = (float(np.median(db)), min(db), max(db))
    return found


def diagnose(run: Run, ceiling: dict, desk: dict) -> Verdict:
    measured = run.measured_db
    if not measured:
        return _stopped_short(run)
    if run.report.get("stopped"):
        return Verdict([f"The run was stopped after the ear checks: {run.report['stopped']}.",
                        *([f"Also seen: {'; '.join(_changes(run))}."] if _changes(run) else [])],
                       "Sort out what stopped it before going further, and run again.")
    failing = [side for side, db in measured.items() if db < GOAL_DB]
    if not failing:
        fine = [f"Nothing: each ear checked got at least {GOAL_DB:.0f} dB."]
        if _changes(run):
            fine.append(f"Also seen, and got over: {'; '.join(_changes(run))}.")
        return Verdict(fine, "Keep the phone and yourself where they are, and listen whether you can hear it.",
                       _listen(run))
    causes = [_why(run, side, measured[side], ceiling, desk) for side in failing]
    first = causes[0]
    return Verdict([c.limited[0] for c in causes], first.next_step, first.command,
                   [word for c in causes for word in c.unsure])


def _listen(run: Run) -> str:
    """The listening run that fits this one: the same tones, and its ears again where it saved them."""
    saved = run.report.get("calibration")
    camera = "" if saved and len(saved.get("places", [])) > 1 else "--no-camera "
    command = f"{LIVE_RUN} {camera}--debug --max-tones {max(run.tones, 1)} --listen"
    fits = run.report.get("saved_calibration_fits", True)  # a rejected one cannot be loaded again
    again = saved and fits and "quick" not in run.report
    return f"{command} --reuse '{run.folder.resolve()}'" if again else command


def _why(run: Run, side: str, got: float, ceiling: dict, desk: dict) -> Verdict:
    """Why one ear stayed under the goal."""
    name = f"{side} ear"
    closer = "Move the MacBook closer to your head, for example half as far, and run again."
    if side in ceiling and ceiling[side] < GOAL_DB:
        return Verdict([f"{name}: the speakers are too weak for the noise there. With perfect readings it would "
                        f"get {ceiling[side]:.0f} dB."], closer)
    hold = run.holds.get(side)
    if hold and hold.misfit > PASSING:
        return Verdict([f"{name}: its hold never passed ({hold.misfit:.0%} unexplained, limit {PASSING:.0%}), so "
                        "cancelling started from rough readings."],
                       "Run again, and at this ear hold the phone still until a hold passes instead of going on.",
                       unsure=[ROUGH])
    usual = desk.get("as measured", {}).get(side)
    tone = run.desk_tone_db[side]
    if usual and run.tones > 1 and tone >= GOAL_DB:
        return Verdict([f"{name}: the loudest tone got {tone:.0f} dB, but all the tones together {got:.1f} dB, so "
                        "the other tones hold it back."], "Run again with only the loudest tone.",
                       f"{LIVE_RUN} --no-camera --debug --max-tones 1",
                       unsure=["The desk has only the loudest tone, so it cannot say why the others did worse."])
    got = tone
    if usual and got > usual[0] - FAR_BELOW:
        return _desk_agrees(name, side, usual[0], desk, closer)
    if not usual:
        return Verdict([f"{name}: got {got:.1f} dB, and the desk could not be set up to say why."], "Run again.")
    seen = _changes(run)
    said = f"{name}: got {got:.1f} dB where the same measurements give {usual[0]:.0f} dB on the desk"
    if seen:
        return Verdict([f"{said}. The run saw: {'; '.join(seen)}."],
                       "Run again with that left alone: volume keys untouched, nothing else busy on the Mac, "
                       "phone and head still.")
    return Verdict([f"{said}, and the run recorded nothing that explains it."],
                   "Run again and keep the phone pressed to the same spot at each ear, head still.",
                   unsure=["A phone or head that moved a little between the holds and the check looks the same "
                           "in this data as a noise that changed."])


def _desk_agrees(name: str, side: str, usual: float, desk: dict, closer: str) -> Verdict:
    quiet = desk.get("quiet phone", {}).get(side, (usual,))[0] - usual
    strong = desk.get("speakers twice as strong", {}).get(side, (usual,))[0] - usual
    if max(quiet, strong) < 2.0:
        return Verdict([f"{name}: the desk gets {usual:.0f} dB too, and neither a quieter phone nor stronger "
                        "speakers helps it much."], closer,
                       unsure=["What holds this ear back is not one of the things the desk can vary."])
    if quiet > strong:
        return Verdict([f"{name}: rough readings at the phone. A phone with no noise of its own would get about "
                        f"{quiet:.0f} dB more."],
                       "Rest the phone on something so it cannot shake during the holds, somewhere with no other "
                       "sounds going on, and run again.",
                       unsure=["The data cannot tell the phone's own noise from other sounds in the room or a "
                               "phone that was not held still."])
    return Verdict([f"{name}: the speakers. Twice as strong at the ear would give about {strong:.0f} dB more."],
                   closer)


def _changes(run: Run) -> list[str]:
    seen = []
    if run.stalls:
        seen.append(f"the sound system lost audio {run.stalls} time{'s' if run.stalls > 1 else ''}")
    if len(set(run.volumes)) > 1:
        seen.append(f"the Mac's volume went {' to '.join(str(v) for v in _turns(run.volumes))}")
    report = run.report
    if report.get("speaker_change", 0.0) > PATHS_CHANGED:
        seen.append(f"the speakers sounded {report['speaker_change']:.0%} different at the end")
    if abs(report.get("noise_change", 0.0)) > NOISE_CHANGED:
        seen.append(f"the noise changed {report['noise_change']:+.0%}")
    for when, key in (("during the holds", "head_moved_holds_m"), ("during the check", "head_moved_check_m")):
        if (report.get(key) or 0.0) > HEAD_MOVED_M:
            seen.append(f"your head moved {report[key] * 100:.0f} cm {when}")
    return seen


def _turns(volumes: list[int]) -> list[int]:
    return [v for i, v in enumerate(volumes) if not i or v != volumes[i - 1]]


def _stopped_short(run: Run) -> Verdict:
    """No ear was checked: say what stood in the way."""
    ended = run.report.get("stopped") or "no report was written, so the program was cut off"
    failed = {side: hold for side, hold in run.holds.items() if hold.misfit > PASSING}
    seen = _changes(run)
    if run.stalls and "stall" in ended:
        return Verdict([f"The Mac's sound stalled {run.stalls} times, and the run gave up: {ended}."],
                       "Close other programs on the Mac, start nothing else while it runs, and run again.")
    if failed:
        limited = [f"{side} ear: no hold passed. The test tones added {hold.added * 1e6:.0f} millionths at the "
                   f"phone and {hold.unexplained * 1e6:.0f} stayed unexplained ({hold.misfit:.0%}, limit "
                   f"{PASSING:.0%}), after {hold.tries} holds." for side, hold in failed.items()]
        verdict = Verdict(limited, "Move the MacBook closer to your head so the test tones are stronger at the "
                          "phone, and hold the phone still.",
                          unsure=[ROUGH])
    elif any("phone" in problem.lower() for problem in run.problems):
        verdict = Verdict([f"The phone: {run.problems[-1]}."],
                          "Unlock the phone, keep its app on screen, and run again.")
    else:
        verdict = Verdict([f"The run ended before an ear was checked: {ended}."], "Run it again.")
    if seen:
        verdict.limited.append(f"Also seen: {'; '.join(seen)}.")
    return verdict


def _words(run: Run, ceiling: dict, desk: dict, verdict: Verdict) -> str:
    ended = run.report.get("stopped") or ("ran to the end" if run.report else "cut off before the end")
    lines = [f"Run {run.folder.name}: {ended}", "",
             f"{'ear':6}{'run':>7}{'desk':>16}{'perfect readings':>18}{'hold':>7}   (dB quieter)"]
    usual = desk.get("as measured", {})
    for side in SIDES:
        got = f"{run.measured_db[side]:.1f}" if side in run.measured_db else "-"
        mid = f"{_db(usual[side][0])} ({_db(usual[side][1])} to {_db(usual[side][2])})" if side in usual else "-"
        best = _db(ceiling[side]) if side in ceiling else "-"
        hold = run.holds.get(side)
        state = "-" if not hold else "passed" if hold.misfit <= PASSING else "failed"
        lines.append(f"{side:6}{got:>7}{mid:>16}{best:>18}{state:>7}")
    lines += ["", "What limited it:", *[f"  {line}" for line in verdict.limited], "",
              f"Next: {verdict.next_step}", f"  {verdict.command}"]
    unsure = [*verdict.unsure, *_left_out(run, desk)]
    if unsure:
        lines += ["", "What this cannot tell:", *[f"  {line}" for line in dict.fromkeys(unsure)]]
    return "\n".join(lines)


def _db(value: float) -> str:
    """Above `MUCH` the figures are mostly the phone's own scatter."""
    return f"{MUCH:.0f}+" if value >= MUCH else f"{value:.0f}"


def _left_out(run: Run, desk: dict) -> list[str]:
    left = []
    if "quick" in run.report:
        left.append("This was a quick run (one hold beside an ear), which is not rebuilt on the desk.")
    elif not desk:
        left.append("No ear was measured, so there is nothing to set the desk up with.")
    if desk and run.tones > 1:
        left.append(f"Only the loudest of the {run.tones} tones is on the desk.")
    volumes = sorted({hold.volume for hold in run.holds.values() if hold.volume is not None})
    if len(volumes) > 1:
        left.append(f"The ears were read at different Mac volumes ({volumes[0]} and {volumes[-1]}), so the desk "
                    "mixes them.")
    if desk and len(run.holds) == 1:
        left.append("Only one ear was measured; the desk gives the other a copy of it and it is not shown.")
    return left
