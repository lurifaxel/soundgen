"""The window's run, driven without a screen: buttons become typed lines, events become what it shows."""

import sys
import time

from noise_cancelling.window.process import Run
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
    assert held == ["left", "right", "left", "right"]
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
