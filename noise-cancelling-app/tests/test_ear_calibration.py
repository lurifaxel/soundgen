import numpy as np
import pytest

from noise_cancelling import simulate_calibration
from noise_cancelling.room.speaker import loudest_command
from noise_cancelling.simulate_calibration import Trial, compare, compare_hum
from noise_cancelling.simulate_ears import Scene
from noise_cancelling.solve.ear_aim import REFERENCE_TURNS, Readings, Reference, aim, measure_ear, measure_reference
from noise_cancelling.solve.ear_aim import TURNS as PATTERN
from noise_cancelling.solve.ear_follow import EarFollower

TURNS = np.array(PATTERN, dtype=complex)
NOISE_AT_MAC = 0.4 - 0.3j
SPEAKERS_AT_MAC = np.array([2.0 + 1.0j, -0.5 + 0.8j])
NOISE_AT_EARS = np.array([0.9 + 0.2j, -0.3 + 0.7j])
SPEAKERS_AT_EARS = np.array([[0.8 - 0.1j, 0.2 + 0.3j], [0.1 + 0.4j, 0.7 + 0.2j]])
DRIFT, CLOCKS = 0.13, -0.05  # rad/s: the noise against the Mac, the phone against the Mac


def _at_mac(times: np.ndarray, commands: np.ndarray) -> np.ndarray:
    return NOISE_AT_MAC * np.exp(1j * DRIFT * times) + commands @ SPEAKERS_AT_MAC


def _calibrate() -> tuple[Reference, list]:
    times = np.arange(len(TURNS)) * 2.0
    reference = measure_reference(Readings(times, _at_mac(times, TURNS), TURNS))
    ears = []
    for side, start in enumerate((20.0, 40.0)):
        times = start + np.arange(len(TURNS)) * 2.0
        ratio = NOISE_AT_EARS[side] / NOISE_AT_MAC
        noise = NOISE_AT_MAC * np.exp(1j * DRIFT * times)
        heard = (ratio * noise + TURNS @ SPEAKERS_AT_EARS[side]) * np.exp(1j * (CLOCKS * times + 1.0))
        ears.append(measure_ear(Readings(times, heard, TURNS), _at_mac(times, TURNS), reference))
    return reference, ears


def test_calibration_recovers_the_speakers_despite_the_noise_and_two_clocks() -> None:
    reference, ears = _calibrate()

    assert reference.paths == pytest.approx(SPEAKERS_AT_MAC)
    assert reference.drift == pytest.approx(DRIFT)
    for side, ear in enumerate(ears):
        # Each ear's row is only known up to the phone clock's turn, which cancels out.
        assert ear.paths / ear.noise == pytest.approx(SPEAKERS_AT_EARS[side] / (NOISE_AT_EARS[side] / NOISE_AT_MAC))


def test_a_tone_found_a_little_off_its_frequency_is_still_followed() -> None:
    drift = 2 * np.pi * 0.15  # rad/s: more than the first and last windows alone could tell apart
    times = np.arange(len(TURNS)) * 2.0
    heard = NOISE_AT_MAC * np.exp(1j * drift * times) + TURNS @ SPEAKERS_AT_MAC

    reference = measure_reference(Readings(times, heard, TURNS))

    assert reference.drift == pytest.approx(drift)
    assert reference.paths == pytest.approx(SPEAKERS_AT_MAC)


def test_a_wandering_noise_does_little_harm_to_what_is_learned_about_the_speakers() -> None:
    rng = np.random.default_rng(1)
    turns = np.array(REFERENCE_TURNS, dtype=complex)
    times = np.arange(len(turns)) * 0.6
    phase = np.cumsum(rng.normal(size=len(turns))) * 0.2  # radians: a few tens of mHz of wander
    heard = NOISE_AT_MAC * np.exp(1j * phase) + turns @ SPEAKERS_AT_MAC

    paths = measure_reference(Readings(times, heard, turns)).paths

    assert np.abs(paths - SPEAKERS_AT_MAC).max() < 0.1 * np.abs(SPEAKERS_AT_MAC).max()


def test_the_aim_silences_both_ears() -> None:
    _, ears = _calibrate()

    commands = aim(ears, NOISE_AT_MAC, limit=10.0) * NOISE_AT_MAC

    assert np.abs(NOISE_AT_EARS + SPEAKERS_AT_EARS @ commands) == pytest.approx([0.0, 0.0], abs=1e-9)


def test_measuring_needs_the_speakers_silent_twice() -> None:
    with pytest.raises(ValueError, match="silent"):
        measure_reference(Readings(np.arange(3.0), np.ones(3, dtype=complex), TURNS[1:4]))


def _follow(limit: float, steps: int = 200, frequency_off: float = 0.02) -> tuple[EarFollower, np.ndarray]:
    reference, ears = _calibrate()
    follower = EarFollower(reference, aim(ears, NOISE_AT_MAC, limit), limit)
    for time in range(100, 100 + steps):
        noise = NOISE_AT_MAC * np.exp(1j * (DRIFT + frequency_off) * time)
        follower.update(float(time), noise + follower.commands(float(time)) @ SPEAKERS_AT_MAC)
    later = 100 + steps - 0.5
    noise = np.exp(1j * (DRIFT + frequency_off) * later)
    return follower, NOISE_AT_EARS * noise + SPEAKERS_AT_EARS @ follower.commands(later)


def test_the_follower_keeps_the_ears_quiet_when_the_noise_changes_frequency() -> None:
    follower, at_ears = _follow(limit=10.0)

    assert follower.drift == pytest.approx(DRIFT + 0.02, abs=1e-4)
    assert np.abs(at_ears).max() < 0.01


def test_a_speaker_at_its_limit_does_not_make_the_follower_run_away() -> None:
    follower, _ = _follow(limit=0.3)

    assert np.abs(follower.commands(299.0)).max() <= 0.3 + 1e-9
    assert follower.drift == pytest.approx(DRIFT + 0.02, abs=1e-4)


def test_calibrating_quiets_both_ears_in_simulated_rooms() -> None:
    result = compare(Trial(follow_sec=20.0), [200.0], rooms=10)[0]

    assert result["median_db"] > 10.0


def test_simulated_test_tones_stay_within_what_the_speakers_can_play(monkeypatch) -> None:
    played = []
    reading = simulate_calibration._Room.reading

    def noted(room, place, time_sec, commands, **kwargs):
        played.append(np.abs(commands).max())
        return reading(room, place, time_sec, commands, **kwargs)

    monkeypatch.setattr(simulate_calibration._Room, "reading", noted)

    compare(Trial(scene=Scene(headroom_db=-10.0), follow_sec=4.0), [200.0], rooms=1)

    assert max(played) <= loudest_command(200.0, -10.0) + 1e-9  # the same at any tone above 130 Hz


def test_a_whole_hum_gets_quieter_at_both_ears() -> None:
    result = compare_hum(Trial(follow_sec=10.0), rooms=4)

    assert result["median_db"] > 6.0


def test_a_noise_that_stops_and_returns_is_cancelled_again() -> None:
    reference, ears = _calibrate()
    follower = EarFollower(reference, aim(ears, NOISE_AT_MAC, 10.0), 10.0)
    rng = np.random.default_rng(2)
    for step in range(600):
        time = 100.0 + 0.4 * step
        noise = NOISE_AT_MAC * np.exp(1j * DRIFT * time) * (0.0 if 100 <= step < 300 else 1.0)
        hiss = 0.005 * complex(*rng.normal(size=2))
        follower.update(time, noise + follower.commands(time) @ SPEAKERS_AT_MAC + hiss)
        if step == 299:
            assert np.abs(follower.commands(time)).max() < 0.05 * np.abs(aim(ears, NOISE_AT_MAC, 10.0)).max()

    between = time + 0.2  # a wrong pitch can look right at the readings and wrong between them
    at_ears = NOISE_AT_EARS * np.exp(1j * DRIFT * between) + SPEAKERS_AT_EARS @ follower.commands(between)

    assert np.linalg.norm(at_ears) < 0.1 * np.linalg.norm(NOISE_AT_EARS)


def test_the_calibration_does_not_survive_a_moved_source_or_a_second_one() -> None:
    def median(**changes) -> float:
        return compare(Trial(follow_sec=20.0, **changes), [200.0], rooms=10)[0]["median_db"]

    steady = median()

    assert median(noise_moved_m=0.5) < steady - 6.0
    assert median(second_level=1.0) < steady - 6.0
