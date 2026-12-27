"""Make `predict.Paths` out of one recording per ear. Start at `paths_from`.

While the microphone and the phone both record, the speakers play a sweep each, then nothing for a while (the
noise alone), then the left sweep again. The phone's sound has its own clock: the two left sweeps tell how fast it
runs, and where it starts does not matter, as the ear's paths and the ear's noise move together.
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np
from scipy import signal

from noise_cancelling.solve.predict import LEAD, PATH, RATE, Paths

SWEEP_SEC, GAP_SEC, NOISE_SEC = 8.0, 0.8, 12.0  # long sweeps stand out of the noise
SWEEP_LEVEL = 0.1
SWEEP_HZ = (30.0, 1950.0)  # to the top: what is not measured at the microphone runs away
EAR_LATER = 6  # samples after the microphone's that an ear's sound is put, when the two clocks are lined up
NOISE_TAPS = PATH


@dataclass(frozen=True)
class Plan:
    """What the speakers play (samples × 2) and where its parts start."""

    sound: np.ndarray
    sweep: np.ndarray
    starts: tuple[int, int, int]  # left, right, left again
    noise: slice


def plan() -> Plan:
    t = np.arange(int(SWEEP_SEC * RATE)) / RATE
    sweep = SWEEP_LEVEL * signal.chirp(t, SWEEP_HZ[0], SWEEP_SEC, SWEEP_HZ[1], method="logarithmic")
    sweep *= signal.windows.tukey(t.size, 0.05)
    gap, quiet = int(GAP_SEC * RATE), int(NOISE_SEC * RATE)
    left, right = gap, 2 * gap + t.size
    heard_from = right + t.size + gap
    again = heard_from + quiet
    sound = np.zeros((again + t.size + gap, 2))
    for start, speaker in ((left, 0), (right, 1), (again, 0)):
        sound[start : start + t.size, speaker] = sweep
    return Plan(sound, sweep, (left, right, again), slice(heard_from, heard_from + quiet))


def weights(recorded: np.ndarray, how: Plan, size: int) -> np.ndarray:
    """How much each pitch of a recording is to be believed: little where the noise alone is loud, as at its tones."""
    hz, power = signal.welch(recorded[how.noise], RATE, nperseg=4096)
    wanted = np.fft.rfftfreq(size, 1 / RATE)
    power = np.interp(wanted, hz, power)
    return 1.0 / (power + float(np.median(power[(wanted > SWEEP_HZ[0]) & (wanted < SWEEP_HZ[1])])))


def response(recorded: np.ndarray, how: Plan, start: int) -> np.ndarray:
    """The path the sweep that started at `start` took, from lag 0 to `PATH`: the one that explains the recording
    best with each pitch weighted by `weights`, so that a loud tone of the noise is stepped over."""
    size = 1 << int(np.ceil(np.log2(recorded.size + how.sweep.size)))
    piece, sent = np.zeros(size), np.zeros(size)
    end = min(start + how.sweep.size + PATH, recorded.size)
    piece[start:end] = recorded[start:end]
    sent[start : start + how.sweep.size] = how.sweep
    spectrum, weight = np.fft.rfft(sent), weights(recorded, how, size)
    own = np.fft.irfft(weight * np.abs(spectrum) ** 2, size)[:PATH]
    other = np.fft.irfft(weight * np.conj(spectrum) * np.fft.rfft(piece), size)[:PATH]
    own[0] *= 1.0001  # so that pitches the sweep leaves out stay small
    lags = np.abs(np.arange(PATH)[:, None] - np.arange(PATH)[None, :])
    return np.linalg.solve(own[lags], other)


def lag(recorded: np.ndarray, how: Plan, start: int) -> float:
    """How many samples after the sweep was sent it is loudest in `recorded`, to a part of a sample."""
    size = 1 << int(np.ceil(np.log2(recorded.size + how.sweep.size)))
    sent = np.zeros(size)
    sent[start : start + how.sweep.size] = how.sweep
    spectrum = weights(recorded, how, size) * np.conj(np.fft.rfft(sent))
    match = np.fft.irfft(np.fft.rfft(recorded, size) * spectrum, size)
    reach = 3 * RATE  # the two recordings start at most this far apart
    around = np.concatenate([match[-reach:], match[:reach]])
    top = int(np.argmax(np.abs(around[1:-1]))) + 1
    before, at, after = np.abs(around[top - 1 : top + 2])
    return top - reach + 0.5 * (before - after) / (before - 2 * at + after)


def lined_up(phone: np.ndarray, mac: np.ndarray, how: Plan) -> tuple[np.ndarray, float]:
    """The phone's recording on the microphone's clock, and how much faster its clock is."""
    left, again = how.starts[0], how.starts[2]
    first = lag(phone, how, left)
    mac_first = lag(mac, how, left)
    fast = (_apart(phone, how, first) - _apart(mac, how, mac_first)) / (again - left)
    at = np.arange(mac.size)
    return np.interp(at + first - mac_first - EAR_LATER + fast * (at - left), np.arange(phone.size), phone), fast


def _apart(recorded: np.ndarray, how: Plan, first: float) -> float:
    """How many samples later the second left sweep's path comes than the first's: the whole paths are compared,
    which noise and echoes disturb less than where each is loudest."""
    early, size = int(np.floor(first)) - 40, 1 << 14
    shifted = np.concatenate([recorded[max(early, 0) :], np.zeros(max(-early, 0) + max(early, 0))])[: recorded.size]
    one, two = (np.fft.rfft(response(shifted, how, how.starts[i]), size) for i in (0, 2))
    fine = 16
    match = np.fft.irfft(two * np.conj(one), size * fine)
    around = np.concatenate([match[-20 * fine :], match[: 20 * fine]])
    top = int(np.argmax(around[1:-1])) + 1
    before, at, after = around[top - 1 : top + 2]
    return (top + 0.5 * (before - after) / (before - 2 * at + after)) / fine - 20


def noise_path(mac: np.ndarray, ear: np.ndarray) -> np.ndarray:
    """The filter that makes the ear's noise out of the microphone's, `LEAD` samples early."""
    size = 1 << int(np.ceil(np.log2(2 * mac.size)))
    heard = np.fft.rfft(mac, size)
    early = np.concatenate([np.zeros(LEAD), ear[:-LEAD]])
    own = np.fft.irfft(np.abs(heard) ** 2, size)[:NOISE_TAPS]
    other = np.fft.irfft(np.fft.rfft(early, size) * np.conj(heard), size)[:NOISE_TAPS]
    own[0] *= 1.001  # so that bare tones can still be solved
    lags = np.abs(np.arange(NOISE_TAPS)[:, None] - np.arange(NOISE_TAPS)[None, :])
    return np.linalg.solve(own[lags], other)


def paths_from(how: Plan, takes: list[tuple[np.ndarray, np.ndarray]]) -> tuple[Paths, np.ndarray]:
    """`takes` holds (microphone, phone) for the left and the right ear. Also gives the noise at the microphone."""
    noise, ears, mine = [], [], []
    for mac, phone in takes:
        at_mac = [response(mac, how, how.starts[0]), response(mac, how, how.starts[1])]
        ear, fast = lined_up(phone, mac, how)
        # The phone's gain is not the microphone's: the noise is made equally loud at both, as it nearly is.
        ear = ear * np.std(mac[how.noise]) / max(float(np.std(ear[how.noise])), 1e-12)
        noise.append(noise_path(mac[how.noise], ear[how.noise]))
        ears.append([response(ear, how, how.starts[0]), response(ear, how, how.starts[1])])
        mine.append(at_mac)
        print(f"the phone's clock runs {fast * 1e6:+.0f} ppm against the Mac's", flush=True)
    paths = Paths(np.array(noise), np.array(ears), np.mean(mine, axis=0))
    return paths, takes[-1][0][how.noise]
