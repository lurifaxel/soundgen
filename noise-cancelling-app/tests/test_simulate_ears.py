import math

import numpy as np
import pytest

from noise_cancelling.room.echoes import Room, mirror_images, sound_at
from noise_cancelling.room.head import HEAD_RADIUS, SPEED_OF_SOUND, Head, pressure
from noise_cancelling.room.speaker import best_commands, loudest_command
from noise_cancelling.simulate import LoopConfig, run_loop
from noise_cancelling.simulate_ears import Scene, compare, hear, reduction_db

HEAD = Head((2.0, 1.5, 1.2))
SOURCE = np.array([[2.9, 2.6, 1.0]])


# The head


@pytest.mark.parametrize("frequency_hz", [80.0, 500.0, 2000.0])
def test_no_sound_moves_through_the_surface_of_the_head(frequency_hz: float) -> None:
    outward = np.array([0.6, -0.48, 0.64])
    step = 1e-5
    at = [pressure(SOURCE, np.array(HEAD.center) + (HEAD_RADIUS + d) * outward, HEAD, frequency_hz)[0, 0]
          for d in (0.0, step, 2 * step)]
    slope = abs(-3 * at[0] + 4 * at[1] - at[2]) / (2 * step)
    wave_slope = abs(at[0]) * 2 * math.pi * frequency_hz / SPEED_OF_SOUND

    assert slope < 0.01 * wave_slope


def test_swapping_speaker_and_microphone_changes_nothing() -> None:
    other = np.array([[1.8, 1.3, 1.3]])

    assert pressure(SOURCE, other, HEAD, 700.0)[0, 0] == pytest.approx(pressure(other, SOURCE, HEAD, 700.0)[0, 0])


def test_at_low_frequency_the_head_hardly_matters() -> None:
    distance = np.linalg.norm(SOURCE[0] - HEAD.center)

    assert abs(pressure(SOURCE, HEAD.ears(), HEAD, 20.0)) == pytest.approx(1 / (4 * math.pi * distance), rel=0.1)


def test_the_ear_facing_a_high_tone_hears_it_louder() -> None:
    left, right = abs(pressure(np.array([[4.0, 2.5, 1.2]]), HEAD.ears(), HEAD, 3000.0)[:, 0])

    assert right > 2 * left


def test_turning_the_head_moves_the_ears() -> None:
    left, right = Head((0.0, 0.0, 0.0), turn_deg=90.0).ears()  # nose to the left, right ear to the screen

    assert right == pytest.approx([0.0, HEAD_RADIUS, 0.0])
    assert left == pytest.approx([0.0, -HEAD_RADIUS, 0.0])


def test_a_speaker_inside_the_head_is_refused() -> None:
    with pytest.raises(ValueError, match="inside the head"):
        pressure(np.array([HEAD.center]), HEAD.ears(), HEAD, 100.0)


# Echoes


def test_first_echoes_come_from_behind_each_wall() -> None:
    room = Room(size=(4.0, 3.0, 2.5), max_bounces=1)
    places, strengths = mirror_images(np.array([1.0, 1.0, 1.0]), room)

    assert places[0] == pytest.approx([1.0, 1.0, 1.0])
    assert strengths == pytest.approx([1.0] + 6 * [room.reflection()])
    assert {tuple(p) for p in places[1:]} == {(-1, 1, 1), (7, 1, 1), (1, -1, 1), (1, 5, 1), (1, 1, -1), (1, 1, 4)}


def test_no_echo_time_means_only_the_direct_sound() -> None:
    open_space = sound_at(SOURCE, HEAD.ears(), HEAD, Room(echo_time_sec=0.0), 200.0)

    assert open_space == pytest.approx(pressure(SOURCE, HEAD.ears(), HEAD, 200.0))


def test_counting_more_echoes_hardly_changes_the_average_level() -> None:
    sources = np.random.default_rng(1).uniform(0.3, [3.7, 0.4, 2.2], size=(30, 3)) + [0.0, 2.5, 0.0]
    default, longer = (np.mean(np.abs(sound_at(sources, HEAD.ears(), HEAD, room, 200.0)) ** 2)
                       for room in (Room(), Room(max_bounces=24)))

    assert 10 * math.log10(default / longer) == pytest.approx(0.0, abs=1.5)


# Speakers


def test_the_macbook_has_less_to_give_in_the_bass() -> None:
    assert loudest_command(200.0, 0.0) == pytest.approx(1.0)
    assert 20 * math.log10(loudest_command(100.0, 0.0)) == pytest.approx(-9.0)


def test_commands_stay_within_the_limit_and_still_help() -> None:
    paths = np.array([[1.0, 0.8j], [0.7, 0.9]])
    noise = np.array([1.0 + 1j, -2.0])
    free = best_commands(paths, noise, limit=100.0)
    held = best_commands(paths, noise, limit=0.5)

    assert paths @ free == pytest.approx(-noise)
    assert np.abs(held).max() == pytest.approx(0.5, rel=1e-3)
    assert reduction_db(noise, paths @ free) > reduction_db(noise, paths @ held) > 0.0


def test_one_speaker_at_its_limit_does_not_hold_back_the_other() -> None:
    assert best_commands(np.eye(2), np.array([2.0, 1.0]), limit=1.0) == pytest.approx([-1.0, -1.0])


def test_no_other_commands_within_the_limit_do_better() -> None:
    rng = np.random.default_rng(4)
    for _ in range(5):
        paths = np.array([[1.0, 0.9j], [0.9, 1.0j]]) + 0.1 * rng.normal(size=(2, 2))
        noise = 3.0 * (rng.normal(size=2) + 1j * rng.normal(size=2))
        left = np.linalg.norm(noise + paths @ best_commands(paths, noise, limit=1.0))
        tries = np.sqrt(rng.uniform(0.5, 1.0, (2, 20_000))) * np.exp(2j * math.pi * rng.uniform(size=(2, 20_000)))

        assert left <= np.linalg.norm(noise[:, None] + paths @ tries, axis=0).min() + 1e-6


# Strategies


def _medians(**changes) -> dict[str, float]:
    frequency_hz = changes.pop("frequency_hz", 200.0)
    error = changes.pop("head_error_m", 0.0)
    results = compare(Scene(**changes), [frequency_hz], noises=30, head_error_m=error)
    return {str(r["strategy"]): float(r["median_db"]) for r in results}


def test_two_signals_silence_both_ears_when_nothing_limits_them() -> None:
    assert _medians(headroom_db=80.0)["two signals"] == 60.0


def test_aiming_at_the_ears_beats_aiming_at_the_phone() -> None:
    result = _medians()

    assert result["phone"] < result["one signal"] < result["two signals"]


def test_a_wrong_head_position_costs_reduction() -> None:
    exact, near, far = (_medians(headroom_db=40.0, head_error_m=e)["two signals"] for e in (0.0, 0.02, 0.08))

    assert exact > near > far


def test_the_real_controller_leaves_the_ears_as_the_phone_strategy_predicts() -> None:
    scene = Scene(headroom_db=60.0)
    sound = hear(scene, np.array([1.0, 3.0, 1.5]), scene.head, 200.0)
    paths_at_ears = sound.ear_paths.sum(axis=1)
    path_at_phone = sound.phone_paths.sum()
    predicted = sound.noise_at_ears - paths_at_ears * sound.noise_at_phone[0] / path_at_phone
    expected = -20 * np.log10(np.abs(predicted / sound.noise_at_ears))

    relative = zip(sound.noise_at_ears / sound.noise_at_phone[0], paths_at_ears / path_at_phone, strict=True)
    result = run_loop(LoopConfig(frequency_hz=200.0, elsewhere=tuple((complex(n), complex(p)) for n, p in relative)))

    assert result["median_reduction_db"] > 25.0
    assert result["elsewhere_median_db"] == pytest.approx(expected, abs=0.7)
