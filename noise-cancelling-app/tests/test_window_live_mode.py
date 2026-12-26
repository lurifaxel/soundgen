"""The live cancel mode in the window: what its printed lines show, and the speakers' level."""

from noise_cancelling.window.live import Live
from noise_cancelling.window.live_mode import watched
from noise_cancelling.window.state import State


def test_its_lines_give_the_switch():
    state = State()
    state.live_line("Listening. Keep the phone by your ear.")
    assert not state.choices
    state.live_line("cancelling 100.0 Hz. Enter switches it off and on, q and Enter stops.")
    assert state.cancelling and [c.line for c in state.choices] == ["", "q"]
    state.live_line("cancelling OFF")
    assert state.cancelling is False and state.choices[0].label == "Turn cancelling on"
    state.live_line("100 Hz off: -70 dB")
    assert state.messages[-1] == "100 Hz off: -70 dB" and state.cancelling is False


def test_the_speakers_level_reaches_the_graphs():
    class Tones:
        def set(self, *args) -> None:
            pass

    said = []
    tones = watched(Tones, lambda line, flush: said.append(line))()
    for amplitude in (0.06, 0.06, 0.0):
        tones.set(0, 100.0, amplitude, 0.0)
    assert said == ["window-speakers 0.5", "window-speakers 0.0"]
    live = Live(server=None)
    live.line(said[0])
    now = live.sample(True)
    assert (now.left, now.right) == (0.5, 0.5)


def test_with_ears_it_offers_the_other_spot_and_one_ear():
    state = State()
    state.live_line("now: at the phone")
    state.live_line("cancelling 100.0 Hz. Enter switches it off and on, q and Enter stops.")
    assert [c.line for c in state.choices] == ["", "e", "b", "l", "r", "q"]
    state.live_line("asked: Hold the phone at your LEFT ear, microphone by the ear, and press Enter.")
    assert state.choices[0].line == "" and "press Enter" not in state.detail
    state.live_line("now: at the ears, the left ear only")
    assert state.title == "Quiet at the ears, the left ear only"
    assert [c.line for c in state.choices] == ["", "p", "b", "l", "r", "c", "a", "q"]


def test_the_speakers_level_counts_how_hard_each_speaker_plays():
    class Tones:
        def set(self, *args) -> None:
            pass

        def set_balance(self, *args) -> None:
            pass

    said = []
    tones = watched(Tones, lambda line, flush: said.append(line))()
    tones.set_balance(0, 0.03j, 0.01)
    tones.set(0, 100.0, 1.0, 0.0)
    assert said == ["window-speakers 0.25"]
