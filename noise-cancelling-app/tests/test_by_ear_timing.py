"""The by-ear replay: what was pressed is pressed again, and retimings are found. In a made-up room, silent."""

from noise_cancelling.first_run.rehearsal import SimulatedRig
from scripts import by_ear_timing as timing


def test_presses_come_from_the_saved_run_in_order() -> None:
    history = [{"t": 10.0, "kind": "slides"}, {"t": 12.0, "kind": "quieter", "yes": False},
               {"t": 13.0, "kind": "followed", "phase_deg": 0.0}, {"t": 14.0, "kind": "slid", "position": 0.8},
               {"t": 15.0, "kind": "answer"}, {"t": 16.0, "kind": "off"}]
    assert timing.lines_from(history) == [(2.0, "n"), (4.0, "v 0.8"), (5.0, "y"), (6.0, "t")]


def test_a_retiming_is_found_across_the_wrap_of_the_circle() -> None:
    def followed(t, phase):
        return {"kind": "followed", "t": t, "phase_deg": phase}

    assert timing.jumps([followed(0.0, 170.0), followed(1.0, -175.0), followed(2.0, -100.0)]) == [(2.0, 75)]


def test_a_saved_run_plays_through_in_a_made_up_room() -> None:
    rig = SimulatedRig()
    presses = [(2.0, "n"), (4.0, "v 0.7"), (6.0, "y"), (20.0, "t"), (25.0, "t")]
    result, history = timing.replay(rig, presses, lambda: rig.now)
    assert result.startswith("RESULT: "), result
    assert any(e["kind"] == "followed" for e in history) and any(e["kind"] == "slid" for e in history)
    print(result)
