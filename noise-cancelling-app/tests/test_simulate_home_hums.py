"""A hum that is mostly tone gets much quieter; a fan with a faint tone does not."""

from noise_cancelling import simulate_home_hums as hums


def drop(name: str) -> float:
    tones, rest, band = hums.EXAMPLES[name]
    pascal = hums.example(tones, rest, band)
    return hums.dba(pascal) - hums.dba(hums.cancel(pascal, [f for f, _ in tones], 1))


def test_only_the_tonal_hum_gets_much_quieter():
    assert drop("buzz from mains gear") > 6.0
    assert drop("fan or ventilation") < 1.0
