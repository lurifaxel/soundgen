"""The masking sound, on a made-up fan's rush."""

import contextlib

import numpy as np

from noise_cancelling.masking import player as player_module
from noise_cancelling.masking import run
from noise_cancelling.masking.player import MAX_DB, PEAK, Player
from noise_cancelling.masking.sounds import BANDS_HZ, NAMES, RATE, a_rms, make_sounds, room_shape, shaped_noise


def fan(level=0.02):
    """A rush that is strongest around 400 Hz."""
    shape = -12 * np.abs(np.log2(BANDS_HZ / 400))
    noise = shaped_noise(shape, np.random.default_rng(7))[: 5 * RATE, 0]
    return noise * level / np.std(noise)


def block(player, seconds):
    out = []
    for _ in range(int(seconds * RATE / 1024)):
        data = np.zeros((1024, 2), dtype=np.float32)
        player(data, 1024)
        out.append(data)
    return np.concatenate(out)


def test_sounds_follow_the_room_and_repeat_without_a_seam():
    shape = room_shape(fan())
    assert abs(np.log2(BANDS_HZ[np.argmax(shape)] / 400)) < 0.5
    sounds = make_sounds(shape)
    assert list(sounds) == list(NAMES)
    for sound in sounds.values():
        assert np.isclose(a_rms(sound), 1, rtol=0.01)
        steps = np.abs(np.diff(sound, axis=0))
        assert np.abs(sound[0] - sound[-1]).max() <= np.quantile(steps, 0.999)
    soft = room_shape(sounds["soft noise"][: 5 * RATE, 0])
    middle = (BANDS_HZ >= 150) & (BANDS_HZ <= 2000)
    assert np.abs((soft - soft.max()) - (shape - shape.max()))[middle].max() < 4


def test_it_fades_in_gets_no_louder_by_itself_and_stops_quietly():
    player = Player(make_sounds(room_shape(fan())))
    first = block(player, 1.0)
    later = block(player, 6.0)[-RATE:]
    assert first.std() < 0.3 * later.std()
    assert np.isclose(player.gain, 10 ** (player_module.START_DB / 20))
    much_later = block(player, 60.0)[-RATE:]
    assert much_later.std() < 1.5 * later.std()
    for _ in range(30):
        player.key("+")
    assert player.level_db == MAX_DB
    loudest = block(player, 2.0)
    assert np.abs(loudest).max() <= PEAK + 1e-6
    player.key("q")
    block(player, 1.0)
    assert player.silent


def test_each_digit_turns_its_own_sound_on_and_off():
    player = Player(make_sounds(room_shape(fan())))
    alone = block(player, 8.0)[-RATE:]
    assert player.key("3") and not player.key("9") and not player.key("x")
    block(player, 2.0)
    assert list(player.mix) == [0.5, 0, 0.5]
    assert block(player, 4.0).std() < 1.4 * alone.std()  # two are no louder than one
    player.key("1")
    player.key("3")
    block(player, 1.0)
    assert np.abs(block(player, 0.1)).max() == 0
    player.key("2")
    block(player, 1.0)
    assert list(player.mix) == [0, 1, 0]
    assert block(player, 0.5).std() > 0
    player.key("t")
    block(player, 1.0)
    assert np.abs(block(player, 0.1)).max() == 0
    player.key("t")
    assert player.playing == {1}


def test_a_rumbling_room_does_not_clip_at_the_loudest():
    sounds = make_sounds(-9 * np.log2(BANDS_HZ / BANDS_HZ[0]))
    for sound in sounds.values():
        assert np.mean(np.abs(sound) * 10 ** (MAX_DB / 20) > PEAK) < 0.01


def test_a_blocked_microphone_gets_the_general_shape():
    assert np.all(np.diff(run.heard_shape(np.zeros(5 * RATE))) < 0)


def test_the_keys_are_logged_until_quit(tmp_path, monkeypatch):
    player = Player(make_sounds(room_shape(fan())))
    keys = iter(["2", "+", "q"])

    def sleep(seconds):
        block(player, 0.5)

    monkeypatch.setattr(run.time, "sleep", sleep)
    log = run.play(player, contextlib.nullcontext(), lambda: next(keys, None))
    assert ["2 rain: ON" in what for _, what in log[1:-1]] == [True, True]
    assert log[-1][1] == "quit"
    assert run.save(room_shape(fan()), log, tmp_path).exists()
