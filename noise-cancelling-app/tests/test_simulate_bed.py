from argparse import Namespace

from noise_cancelling.simulate_bed import one_case


def test_one_bedroom_gets_quieter_and_the_limit_holds():
    args = Namespace(seed=1, bounces=2, reading=0.0, headroom_db=15.0, cap=2.0)
    case = one_case(0, 150.0, args)
    assert case["side", "mac", "limited"][0] > 6.0
    assert case["back", "mac + 1", "limited"][0] >= case["back", "mac", "limited"][0] - 0.5
    assert case["side", "mac", "loudest"] < case["side", "hum alone"] + 6.0
