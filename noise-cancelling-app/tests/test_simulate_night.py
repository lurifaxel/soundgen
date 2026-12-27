from noise_cancelling.simulate_night import run


def test_a_night_stays_gentle_and_the_quiet_comes_back_after_a_fridge_and_a_rustle() -> None:
    found = run()
    stretches = found["stretches"]

    assert found["rustles"] >= 3
    assert stretches["settled"]["quieter"] > 15.0
    assert stretches["fridge back"]["quieter"] > 10.0
    assert found["tries"] == 1 and stretches["at the end"]["quieter"] > 10.0  # after the safety stop
    assert max(row["anti"] for row in stretches.values()) < 4.0  # the anti-tones alone, against the hum
    assert all(row["heard"] <= row["hum"] + 1.0 for name, row in stretches.items() if name != "fridge off")
