import threading

from noise_cancelling.play.closing import close_or_exit


def test_it_closes_all_and_goes_on_past_one_that_fails() -> None:
    closed, left = [], []

    def broken() -> None:
        raise OSError("no")

    close_or_exit(broken, lambda: closed.append(1), leave=left.append)
    assert closed == [1] and not left


def test_a_close_that_hangs_ends_the_process() -> None:
    left = []
    stuck = threading.Event()
    close_or_exit(stuck.wait, seconds=0.1, leave=left.append)
    stuck.set()
    assert left == [0]
