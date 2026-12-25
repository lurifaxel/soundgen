"""The practice desk's phone at the far end of a wireless link. Start at `WirelessPhone`.

The phone works out each tone's level and angle itself, on its own sample count, so the link does not
touch the numbers. It only makes them, and the commands, arrive late, unevenly, or not at all.
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np

from noise_cancelling.practice.phone_app import TAKES_UP_SEC, PhoneApp
from noise_cancelling.practice.world import World


@dataclass(frozen=True)
class Link:
    delay_sec: float = 0.0  # each way, always
    jitter_sec: float = 0.0  # mean of a further random wait
    stall_share: float = 0.0  # of messages that wait up to `stall_sec` more
    stall_sec: float = 0.0
    lost: float = 0.0  # share of readings that never arrive


LINKS = {
    "usb": Link(),
    "wifi": Link(0.02, 0.03, 0.05, 0.3, 0.02),
    "bad-wifi": Link(0.1, 0.1, 0.1, 1.0, 0.1),
    "awful": Link(0.5, 0.3, 0.2, 2.0, 0.2),
}


class WirelessPhone(PhoneApp):
    def __init__(self, world: World, folder, link: Link, seed: int = 1) -> None:
        super().__init__(world, folder)
        self.link, self.rng = link, np.random.default_rng([seed, 23])
        self.on_the_way: list[tuple[float, dict]] = []  # readings, with when they reach the Mac

    def _wait(self) -> float:
        link = self.link
        wait = link.delay_sec + (self.rng.exponential(link.jitter_sec) if link.jitter_sec else 0.0)
        return wait + (self.rng.uniform(0, link.stall_sec) if self.rng.random() < link.stall_share else 0.0)

    def command(self, payload: dict) -> dict:
        # Commands come over one stream, so a later one never overtakes an earlier one.
        due = self.world.now + TAKES_UP_SEC + self._wait()
        self.pending.append((max(due, self.pending[-1][0]) if self.pending else due, payload))
        return {"ok": True}

    def turn(self) -> None:
        super().turn()
        arrived = [one for one in self.on_the_way if one[0] <= self.world.now]
        for one in sorted(arrived, key=lambda item: item[0]):
            self.on_the_way.remove(one)
            self.bank = one[1]  # as the server keeps whatever came last, even an older reading

    def _report(self) -> None:
        here = self.bank
        super()._report()
        reading, self.bank = self.bank, here
        if self.rng.random() >= self.link.lost:
            self.on_the_way.append((self.world.now + self._wait(), reading))
