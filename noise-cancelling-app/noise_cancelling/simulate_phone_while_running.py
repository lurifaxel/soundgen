"""Can a phone at each ear set the anti-tone while it keeps playing? Start at `main`.

    python -m noise_cancelling.simulate_phone_while_running      # about a minute

Both speakers' anti-tones are varied a little while the phone records at one ear, then the other. From how
the ear's sound follows the variation comes the setting of both speakers that is quietest at both ears. Compared
with today's way: silence, then each speaker alone at about the hum's level. Made-up rooms. The phone's clock
drifts, the hand moves a little, and each reading carries noise.
"""

from __future__ import annotations

from functools import lru_cache

import numpy as np

from noise_cancelling import simulate_always_on as on
from noise_cancelling.room.echoes import sound_at
from noise_cancelling.solve.start_guess import start_guess

WINDOW_SEC = 0.75  # one setting: settle, then read
DRIFT_DEG_PER_SEC = 1.0  # at most: the phone's clock against the Mac's, as heard at the tone
HAND_DEG = 1.0  # the phase of everything at the ear, per window, as a random walk
ROOMS = 150


@lru_cache(maxsize=None)
def room(hz: float, case: int):
    """Noise at each ear and at the Mac, and each speaker to them."""
    rng = np.random.default_rng((1, case))
    scene = on.random_room(on.Scene(), rng)
    noise = on.noise_position(scene, rng)
    places = np.vstack([on.MAC_MICROPHONE, scene.head.ears()])
    sound = sound_at(np.vstack([noise, scene.speakers]), places, scene.head, scene.room, hz)
    return sound[0, 0], sound[0, 1:], sound[1:, 0], sound[1:, 1:]  # mac: noise, speakers; ears: noise, speakers


def turns(base: np.ndarray, step: float, windows: int) -> np.ndarray:
    """The command of each window: what plays, with each speaker moved by `step` either way."""
    pattern = [(1, 1), (-1, 1), (1, -1), (-1, -1)]  # both at once, so that every window says something
    return np.array([base + step / np.sqrt(2) * np.array(pattern[i % len(pattern)]) for i in range(windows)])


def listen(noise: complex, speakers: np.ndarray, commands: np.ndarray, error: float, rng) -> np.ndarray:
    """What the phone reads at one ear, window by window, told against the hum at the Mac."""
    n = len(commands)
    clock = np.radians(rng.uniform(-DRIFT_DEG_PER_SEC, DRIFT_DEG_PER_SEC)) * WINDOW_SEC * np.arange(n)
    hand = np.radians(HAND_DEG) * np.cumsum(rng.standard_normal(n))
    at_ear = noise + commands @ speakers
    wrong = error * abs(noise) / np.sqrt(2) * (rng.standard_normal(n) + 1j * rng.standard_normal(n))
    return np.exp(1j * (rng.uniform(0, 2 * np.pi) + clock + hand)) * at_ear + wrong


def fit(heard: np.ndarray, commands: np.ndarray) -> np.ndarray:
    """(noise, left, right) at the ear, in one common phase, with the clock's drift found by trying."""
    design = np.column_stack([np.ones(len(commands)), commands])
    inverse = np.linalg.pinv(design)
    best = None
    for rate in np.radians(np.linspace(-1.2, 1.2, 49)) * WINDOW_SEC:
        turned = heard * np.exp(-1j * rate * np.arange(len(heard)))
        found = inverse @ turned
        miss = np.linalg.norm(design @ found - turned)
        if best is None or miss < best[0]:
            best = (miss, found)
    return best[1]


def best_setting(ears: list[np.ndarray], start: np.ndarray, most: float) -> np.ndarray:
    """The command for both speakers that leaves least at both ears, each counted against its own noise."""
    rows = np.array([fit_[1:] / abs(fit_[0]) for fit_ in ears])
    wanted = np.array([-fit_[0] / abs(fit_[0]) for fit_ in ears])
    change = np.linalg.pinv(rows, rcond=0.15) @ (wanted - rows @ start)  # no wild push where the two look alike
    found = start + change
    return found / np.maximum(1.0, np.abs(found) / most)


def change_db(noise: np.ndarray, speakers: np.ndarray, command: np.ndarray) -> float:
    return on.heard_change_db(np.abs((noise + speakers @ command) / noise))


def one(hz: float, case: int, step: float, seconds: float, error: float) -> tuple[float, float, float, float]:
    """The change at the ears in dB: now, set while running, set today's way, and the best two speakers can do."""
    rng = np.random.default_rng((2, case))
    mac, mac_speakers, noise, speakers = room(hz, case)
    cancel = -mac / mac_speakers.sum()  # the command, for both speakers, that cancels at the Mac
    most = 4.0 * abs(cancel) * abs(start_guess(hz, "MacBookPro18,3"))
    base = np.full(2, start_guess(hz, "MacBookPro18,3") * cancel)
    windows = max(8, round(seconds / WINDOW_SEC))
    running = turns(base, step * abs(base[0]), windows)
    level = [abs(noise[e]) / (abs(speakers[e, 0]) + abs(speakers[e, 1])) * np.sqrt(2) for e in (0, 1)]
    fits, today = [], []
    for ear in (0, 1):
        fits.append(fit(listen(noise[ear], speakers[ear], running, error, rng), running))
        alone = np.array([np.array(p) * level[ear] for p in
                          [(0, 0), (0, 0), (1, 0), (0, 1), (1j, 0), (0, 1j), (0, 0), (0, 0)]])
        alone = np.tile(alone, (max(1, windows // 8), 1))
        today.append(fit(listen(noise[ear], speakers[ear], alone, error, rng), alone))
    ideal = [np.concatenate([[noise[e]], speakers[e]]) for e in (0, 1)]
    return (change_db(noise, speakers, base),
            change_db(noise, speakers, best_setting(fits, base, most)),
            change_db(noise, speakers, best_setting(today, base, most)),
            change_db(noise, speakers, best_setting(ideal, base, most)))


def wobble_db(step: float) -> float:
    """How far the tone swells and dips at the ears while it is varied, where it was 10 dB down: median room."""
    found = []
    for case in range(ROOMS):
        mac, mac_speakers, noise, speakers = room(100.0, case)
        cancel = -mac / mac_speakers.sum()
        commands = turns(np.zeros(2), step * abs(start_guess(100.0, "MacBookPro18,3") * cancel), 4)
        for ear in (0, 1):
            left = 10 ** (-10 / 20) * abs(noise[ear])
            heard = np.abs(left * np.exp(1j * np.arange(8)[:, None] * np.pi / 4) + commands @ speakers[ear])
            found.append(20 * np.log10(heard.max() / heard.min()))
    return float(np.median(found))


def table(step: float, seconds: float, error: float) -> str:
    found = np.array([one(hz, case, step, seconds, error) for hz in (100.0, 150.0) for case in range(ROOMS)])
    part = [f"{np.median(found[:, i]):+5.1f} {np.mean(found[:, i] <= -10):4.0%} {np.mean(found[:, i] >= 1):4.0%}"
            for i in range(4)]
    worse = np.mean(found[:, 1] > found[:, 2] + 3)
    return f"{step:5.2f} {seconds:4.0f} {error:5.2f} | " + " | ".join(part) + f" | {worse:4.0%}"


def main() -> None:
    print("median dB, share 10 dB quieter or more, share 1 dB louder or more")
    print(" step  sec error | before          | while running   | today's way     | two speakers' best | 3 dB worse")
    for step in (0.1, 0.25, 0.5):
        print(f"step {step}: the tone varies by {wobble_db(step):.0f} dB where it had been 10 dB down")
    for error in (0.03, 0.1):
        for step in (0.1, 0.25, 0.5):
            for seconds in (12, 24):
                print(table(step, seconds, error), flush=True)


if __name__ == "__main__":
    main()
