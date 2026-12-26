"""The window's run, driven without a screen: buttons become typed lines, events become what it shows."""

import sys
import time
from datetime import UTC, datetime
from itertools import groupby

from noise_cancelling.window.problems import plain_problem
from noise_cancelling.window.process import Run, run_options
from noise_cancelling.window.start import web_phone_problem
from noise_cancelling.window.state import State

PRACTICE = [sys.executable, "-m", "noise_cancelling.window.practice", "--no-camera", "--max-tones", "1",
            "--listen", "--listen-rounds", "0"]


def drive(run: Run, state: State, until, press=None) -> None:
    deadline = time.monotonic() + 90.0
    while not until():
        assert time.monotonic() < deadline, (state, run.output())
        ended = run.ended()
        run.output()
        for event in run.events():
            state.take(event)
        if ended:
            state.end(run.why_stopped())
        elif state.choices and press:
            line, state.choices = press(state), []
            run.send(line)
        time.sleep(0.02)


def test_a_practice_run_shows_each_ear_and_switches_off_and_on():
    run, state, held, switched = Run(PRACTICE), State(), [], []

    def press(state: State) -> str:
        if state.ear:
            held.append(state.ear)
        if state.cancelling is None:
            return state.choices[0].line
        switched.append(state.cancelling)
        return state.choices[1 if len(switched) > 2 else 0].line  # off, on, then Finish

    drive(run, state, lambda: state.finished, press)
    # The same ear may be asked for again, as when the Mac is turned up and measures anew.
    assert [ear for ear, _ in groupby(held)] == ["left", "right", "left", "right"]
    assert switched == [True, False, True]
    assert min(state.reductions.values()) > 0 and set(state.reductions) == {"left", "right"}
    assert state.title == "Done"


def test_stop_ends_the_run_and_says_so():
    run, state = Run(PRACTICE), State()
    drive(run, state, lambda: bool(state.choices))
    run.stop()
    drive(run, state, lambda: state.finished)
    assert (state.title, state.detail) == ("Stopped", "The sound is off. Stopped by you.")


def test_a_failed_step_offers_what_the_terminal_does():
    state = State()
    state.take({"kind": "prompt", "words": "Problem with the LEFT ear hold: unsteady\n"
                                          "Press Enter to try again, c to go on anyway, or q to stop."})
    assert [(c.label, c.line) for c in state.choices] == [("Try again", ""), ("Go on anyway", "c"), ("Stop", "q")]
    state.take({"kind": "prompt", "words": "Problem with x: y\nIt has failed 3 times. Type c to go on anyway, "
                                          "or press Enter to stop."})
    assert [(c.label, c.line) for c in state.choices] == [("Go on anyway", "c"), ("Stop", "")]


def test_the_switch_returns_after_a_question_while_listening():
    state = State()
    state.take({"kind": "say", "words": "anti-tones OFF"})
    state.take({"kind": "prompt", "words": "The anti-tones are off: volume changed. Set it back to 40 with the "
                                          "volume keys and press Enter, or q to stop."})
    state.take({"kind": "answer", "prompt": "x", "answer": ""})
    state.take({"kind": "key_poll", "line": None})
    assert state.cancelling is False and state.choices[0].label == "Turn cancelling on"


def test_the_wifi_phone_is_used_only_when_its_server_runs_and_its_page_sends():
    now = datetime.now(UTC).isoformat()
    sending = {"updated_utc": now, "mic_meter": {"is_streaming": True}}
    web = {"run_dir_path": "/app/runs/web_phone", "phone_client_status": sending}
    assert web_phone_problem(None) is None
    assert web_phone_problem({**web, "run_dir_path": "/app/runs/phone_noise_lab"}) is None
    assert web_phone_problem(web) == ""
    for status in ({}, {**sending, "updated_utc": "2020-01-01T00:00:00+00:00"}):
        assert "not sending" in web_phone_problem({**web, "phone_client_status": status})


def test_the_camera_is_on_with_ears_or_several_positions():
    assert run_options([]) == ["--no-camera", "--max-tones", "1"]
    assert run_options(["--ears"]) == ["--max-tones", "1", "--debug"]
    assert run_options(["--positions", "5"]) == ["--max-tones", "1", "--debug", "--positions", "5"]


def test_a_failed_run_is_told_in_one_sentence(tmp_path):
    printed = ["Traceback (most recent call last):", '  File "devices.py", line 28',
               "RuntimeError: could not resolve source output device 'Huset JBL Flip 6'; outputs available: x"]
    assert plain_problem(printed, log=tmp_path / "e.log").startswith("The speaker for the test noise, Huset JBL Flip 6,")
    assert not (tmp_path / "e.log").exists()
    unknown = plain_problem(["Traceback (most recent call last):", "ValueError: odd."], log=tmp_path / "e.log")
    assert unknown.startswith("It failed: odd. Start again")
    assert "Traceback" in (tmp_path / "e.log").read_text()
