"""A saved run can be rebuilt on the practice desk, and the review names what limited it."""

from noise_cancelling.first_run.run import main
from noise_cancelling.practice.from_run import Run, desk_values, read_run
from noise_cancelling.practice.review import diagnose, review


def rehearse(tmp_path):
    return main(["--rehearse", "--no-camera", "--hold-sec", "10", "--sessions", str(tmp_path)],
                ask=lambda prompt: "")


def checked(**db) -> dict:
    return {"ears": [{"side": side, "reduction_db": value} for side, value in db.items()]}


def at(median) -> dict:
    return {side: (median, median, median) for side in ("left", "right")}


def test_a_saved_run_is_reviewed_and_one_cut_off_before_the_report_still_reads(tmp_path) -> None:
    folder = rehearse(tmp_path)

    said = review(read_run(folder), seeds=1)
    assert "What limited it:" in said and "scripts/live_run.py" in said, said

    (folder / "report.json").unlink()
    events = (folder / "events.jsonl").read_text().splitlines(keepends=True)
    right = next(i for i, line in enumerate(events) if '"kind": "prompt"' in line and "RIGHT ear" in line)
    last = next(i for i in range(right, len(events)) if '"kind": "phone_tones"' in events[i])
    (folder / "events.jsonl").write_text("".join(events[: last + 1]))  # cut off in the middle of a hold
    run = read_run(folder)
    assert set(run.holds) == {"left"} and desk_values(run) is not None
    assert "cut off" in diagnose(run, {}, {}).limited[0]


def test_weak_speakers_are_named_before_anything_else(tmp_path) -> None:
    run = Run(tmp_path, checked(left=2.0, right=12.0), [])

    verdict = diagnose(run, {"left": 3.0, "right": 20.0}, {})

    assert verdict.limited == ["left ear: the speakers are too weak for the noise there. With perfect readings it "
                               "would get 3 dB."]


def test_a_gap_to_the_desk_that_nothing_explains_is_called_unknown(tmp_path) -> None:
    run = Run(tmp_path, checked(left=0.0), [])

    verdict = diagnose(run, {"left": 20.0}, {"as measured": at(18.0)})

    assert "recorded nothing that explains it" in verdict.limited[0] and verdict.unsure


def test_a_quieter_phone_that_helps_points_at_rough_readings(tmp_path) -> None:
    run = Run(tmp_path, checked(left=3.0), [])
    desk = {"as measured": at(4.0), "quiet phone": at(12.0), "speakers twice as strong": at(6.0)}

    verdict = diagnose(run, {"left": 20.0}, desk)

    assert "rough readings at the phone" in verdict.limited[0]


def test_a_run_stopped_after_passing_checks_is_not_called_a_success(tmp_path) -> None:
    run = Run(tmp_path, {**checked(left=12.0, right=12.0), "stopped": "runaway: the noise grew"}, [])

    verdict = diagnose(run, {}, {})

    assert "stopped after the ear checks" in verdict.limited[0] and "--listen" not in verdict.command


def test_with_several_tones_the_desk_is_compared_with_the_same_tone(tmp_path) -> None:
    ears = [{"side": "left", "reduction_db": 3.0, "tones_db": [20.0, 0.0]}]
    run = Run(tmp_path, {"ears": ears}, [], tones=2)

    verdict = diagnose(run, {"left": 20.0}, {"as measured": at(20.0)})

    assert "the other tones hold it back" in verdict.limited[0]


def test_the_listening_command_fits_the_run(tmp_path) -> None:
    two_tones = Run(tmp_path, {**checked(left=12.0), "calibration": {"places": [{}]}}, [], tones=2)
    quick = Run(tmp_path, {**checked(left=12.0), "quick": {}}, [], tones=1)

    assert f"--max-tones 2 --listen --reuse '{tmp_path.resolve()}'" in diagnose(two_tones, {}, {}).command
    assert "--reuse" not in diagnose(quick, {}, {}).command
    two_tones.report["saved_calibration_fits"] = False
    assert "--reuse" not in diagnose(two_tones, {}, {}).command
