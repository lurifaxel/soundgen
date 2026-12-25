import importlib.util
from pathlib import Path

spec = importlib.util.spec_from_file_location("live_run", Path(__file__).parents[1] / "scripts" / "live_run.py")
live_run = importlib.util.module_from_spec(spec)
spec.loader.exec_module(live_run)


def test_a_failed_setup_is_explained_in_a_sentence() -> None:
    assert "does not see the phone" in live_run.advice('"detail": "no authorized adb devices found"\n}')
    assert "Unlock the phone" in live_run.advice("...\nphone app did not become foreground after launch\n")
    assert "Unlock the phone" in live_run.advice("Traceback\nRuntimeError: phone app did not become ready before")
    assert "did not pass" in live_run.advice("")


def test_the_summary_is_looked_for_where_the_run_saved_it(tmp_path) -> None:
    assert live_run.sessions_folder(["--sessions", str(tmp_path)]) == tmp_path.resolve()
    assert live_run.sessions_folder([]) == live_run.APP / "runs" / "sessions"


def test_a_setup_that_fails_stops_before_the_run(monkeypatch, capsys) -> None:
    ran = []
    monkeypatch.setenv(live_run.UPDATED, "1")
    monkeypatch.setattr(live_run, "VENV_PYTHON", Path(__file__))
    monkeypatch.setattr(live_run, "install", lambda camera: None)
    monkeypatch.setattr(live_run, "set_up_phone", lambda speakers=None: "The phone is locked.")
    monkeypatch.setattr(live_run.subprocess, "run", lambda *a, **k: ran.append(a))

    assert live_run.main([]) == 1
    assert not ran and "Not started: The phone is locked." in capsys.readouterr().out


class Child:
    def __init__(self, said: str, code: int = 0) -> None:
        self.said, self.returncode, self.pid = said, code, 0

    def communicate(self, timeout: float) -> tuple[str, str]:
        return self.said, ""

    def poll(self) -> int:
        return self.returncode


def test_the_review_is_printed_from_what_limited_the_run(monkeypatch, capsys, tmp_path) -> None:
    said = "Run x\n\ntable\n\nWhat limited it:\n  the speakers\n\nNext: move closer\n"
    monkeypatch.setattr(live_run.subprocess, "Popen", lambda *a, **k: Child(said))

    live_run.review(tmp_path)

    shown = capsys.readouterr().out
    assert "the speakers" in shown and "Next: move closer" in shown and "table" not in shown


def test_a_failing_review_is_one_plain_line(monkeypatch, capsys, tmp_path) -> None:
    monkeypatch.setattr(live_run.subprocess, "Popen", lambda *a, **k: Child("Traceback", code=1))

    live_run.review(tmp_path)

    shown = capsys.readouterr().out
    assert "no review this time" in shown and "Traceback" not in shown


def test_a_slow_review_is_given_up_and_stopped(monkeypatch, capsys, tmp_path) -> None:
    stopped = []

    class Slow(Child):
        def communicate(self, timeout: float) -> tuple[str, str]:
            raise live_run.subprocess.TimeoutExpired("review", timeout)

        def poll(self) -> None:
            return None

    monkeypatch.setattr(live_run.subprocess, "Popen", lambda *a, **k: Slow(""))
    monkeypatch.setattr(live_run.os, "killpg", lambda pid, how: stopped.append(pid))

    live_run.review(tmp_path)

    assert stopped and "no review this time" in capsys.readouterr().out


def test_after_ctrl_c_the_run_is_waited_for(monkeypatch) -> None:
    waits = []

    class Interrupted:
        def wait(self) -> int:
            waits.append(1)
            if len(waits) == 1:
                raise KeyboardInterrupt
            return 0

    monkeypatch.setattr(live_run.subprocess, "Popen", lambda *a, **k: Interrupted())

    assert live_run.first_run([]) == 0 and len(waits) == 2


def test_your_options_add_to_the_usual_ones() -> None:
    assert live_run.with_defaults(["--listen"]) == [*live_run.DEFAULT_OPTIONS, "--listen"]
    assert "--no-camera" not in live_run.with_defaults(["--positions", "4"])
    assert live_run.value_of(["--speakers", "External Headphones"], "--speakers") == "External Headphones"
