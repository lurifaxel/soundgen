"""Two late problems that must not crash a run: no final noise reading, and a phone server out of reach."""

from urllib.error import URLError

from noise_cancelling import ear_rig
from noise_cancelling.first_run.compare import compare_with_simulator


def test_the_comparison_does_without_the_final_noise_reading() -> None:
    report = {"ears": [{"side": "left", "phone_scatter": 0.1, "off_levels": [1.0], "reduction_db": 9.0}],
              "speakers": [{"drift": 0.1}], "command_share_of_limit": 0.5, "mac_scatter": 0.01,
              "probe_amplitude": 0.06, "mac_noise": [4e-4], "frequencies_hz": [100.0],
              "ear_responses": {"left": [{"noise": 1.6, "paths": [0.01, 0.01]}]}}

    lines = compare_with_simulator(report, rooms=2)

    assert not any("level change" in line["what"] for line in lines)


def test_waiting_for_the_phone_outlasts_a_server_out_of_reach(monkeypatch) -> None:
    monkeypatch.setattr(ear_rig.time, "sleep", lambda seconds: None)
    answers = [URLError("refused"), None]

    def phone_tones(self) -> None:
        answer = answers.pop(0)
        if answer:
            raise answer

    monkeypatch.setattr(ear_rig.Rig, "phone_tones", phone_tones)

    assert ear_rig.Rig.wait_for_phone(object.__new__(ear_rig.Rig), 60.0)
