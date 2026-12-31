"""Does always-on start, and come back after the room or the Mac changes? Start at `run`.

The made-up Mac (`always_on/made_up_mac.py`) at the real Mac's delay, 0.94 s. The drop is at a spot where a kept setting
is exact, computed each second from what the speakers really put out, so it judges the app without trusting its own
estimate.

    python scripts/simulate_recovery.py start     # seconds to 6 and 9 dB
    python scripts/simulate_recovery.py change    # what happens after each change, made 30 s in
"""

import sys
from pathlib import Path

import numpy as np
from scipy.signal import hilbert

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from noise_cancelling.always_on import made_up_mac, rehearse_live  # noqa: E402
from noise_cancelling.always_on.profile import predicted_knob  # noqa: E402
from noise_cancelling.always_on.rehearse_live import made_up  # noqa: E402

FS = 48000
ways = ((0.8, 45120), (0.7, 45180))
made_up_mac.WAYS = ways
rehearse_live.WAYS = ways


def run(case, saved=True, secs=90, hz=100.0, lvl=0.004, seed=0, verbose=False):
    live = made_up({}, dead_hz=None)
    ph = np.random.default_rng(seed).uniform(0, 6.28, 4)
    at = 30 * FS

    def hum(s):
        a = np.full(s.shape, lvl)
        f = np.full(s.shape, hz)
        if case == "stops":
            a = np.where((s >= at) & (s < at + 20 * FS), 0, a)
        if case == "louder":
            a = np.where(s >= at, 2 * lvl, a)
        if case == "softer":
            a = np.where(s >= at, 0.5 * lvl, a)
        ph2 = 2 * np.pi * hz * s / FS
        if case == "pitch+2":
            ph2 = np.where(s >= at, 2 * np.pi * (hz * at / FS + (hz + 2) * (s - at) / FS), ph2)
        if case == "pitch+3":
            ph2 = np.where(s >= at, 2 * np.pi * (hz * at / FS + (hz + 3) * (s - at) / FS), ph2)
        if case == "phase":
            ph2 = np.where(s >= at, ph2 + 2.5, ph2)  # compressor restarts at other timing
        return a * np.cos(ph2)

    wob = lambda s: lvl * 0.014 * (np.cos(2 * np.pi * s / FS * 0.37 + ph[0]) * np.cos(2 * np.pi * hz * s / FS + ph[1]))
    live.rig.other = lambda s: hum(s) + wob(s)
    l, r = (live.rig.path(hz) * p / 1.5 for p in (0.8, 0.7))
    b = l + r
    k = predicted_knob(rehearse_live.MODEL, hz) * rehearse_live.EARS_DIFFER
    if saved:
        live.app.recall = lambda f: (k, k) if abs(f - hz) < 1.0 else None
        live.known = lambda f: ((l / b, r / b), abs(b)) if abs(f - hz) < 1.0 else None
    else:
        live.app.strength = 1.0
    moved = {"moved small": (1.3, 60), "moved big": (1.8, 92), "turned": (1.0, 200)}.get(case)
    done = False
    while live.rig.mac.heard_samples < secs * FS and not live.stopped:
        if moved and not done and live.rig.mac.heard_samples >= at:
            live.rig.moved = moved
            done = True
        live.step()
    n = live.rig.mac.heard_samples
    s = np.arange(n)

    def heard(moved_):
        live.rig.moved = moved_
        o = np.zeros(n)
        for sp, g, lt in live.rig.ways():
            o[lt:] += g * live.rig.played[: n - lt, sp]
        return o

    own = heard((1.0, 0))
    if moved:
        own[at:] = heard(moved)[at:]
    full = hum(s)
    an = np.zeros(n, complex)
    # the sound that satisfies the spot: the hum turned and scaled by the setting
    need = -np.real(k * hilbert(full))
    drop = []
    for a in range(0, n - FS, FS):
        seg = slice(a, a + FS)
        ref = np.mean(full[seg] ** 2) * abs(k) ** 2
        ref = ref if ref > 1e-12 else (lvl * abs(k)) ** 2 / 2
        drop.append(-10 * np.log10(np.mean((own[seg] - need[seg]) ** 2) / ref + 1e-9))
    if verbose:
        print(" ".join(f"{i}:{d:.0f}" for i, d in enumerate(drop)))
        for e in live.history:
            if e["kind"] not in ("second", "hearing", "path"):
                print(
                    e.get("kind"), {a: b for a, b in e.items() if a in ("t", "hz", "grown", "still_loud", "why", "bad")}
                )
    return drop, live


def start(drop):
    first = lambda x: next((i for i, d in enumerate(drop) if d >= x), None)
    return first(6), first(9)


def after(drop, live, since=30, secs=90):
    late = drop[since:]
    back = next((i for i in range(len(late)) if i + 3 <= len(late) and min(late[i : i + 3]) >= 6), None)
    return f"worst {min(late):6.1f}  back after {back} s  last 10 s {np.median(drop[-10:]):6.1f}  stopped={bool(live.stopped)}"


CASES = ("pitch+3", "moved small", "moved big", "turned", "stops", "louder", "softer", "pitch+2", "phase")
if __name__ == "__main__":
    what = sys.argv[1:] or ["start", "change"]
    if "start" in what:
        for saved in (True, False):
            for hz in (100.0, 120.0):
                print(
                    "start saved" if saved else "start unsaved",
                    hz,
                    "6 dB / 9 dB at s:",
                    [start(run("none", saved, 40, hz, seed=s)[0]) for s in range(3)],
                    flush=True,
                )
    if "change" in what:
        for c in CASES:
            for saved in (True, False):
                d, l = run(c, saved)
                print(f"{c:12} {'saved' if saved else 'unsaved':8}", after(d, l), flush=True)
