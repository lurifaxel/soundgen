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
    monkeypatch.setattr(live_run, "set_up_phone", lambda: "The phone is locked.")
    monkeypatch.setattr(live_run.subprocess, "run", lambda *a, **k: ran.append(a))

    assert live_run.main([]) == 1
    assert not ran and "Not started: The phone is locked." in capsys.readouterr().out
