"""What a wireless phone link costs, on the practice desk: each scenario over USB and over worse links.

    python scripts/practice_wifi.py                      # 8 desks each
    python scripts/practice_wifi.py --seeds 2 --links usb wifi

Simulated: no hardware and no sound. Writes every run to `--out` and prints what each link costs at the
ears against USB on the same desk.
"""

from __future__ import annotations

import argparse
import json
import multiprocessing
import sys
from functools import partial
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from noise_cancelling.practice import measured, run, world  # noqa: E402
from noise_cancelling.practice.wifi import LINKS, WirelessPhone  # noqa: E402

SCENARIOS = ("baseline", "speakers-as-tonight", "quick")


def one_run(scenario: str, link: str, seed: int, wander_hz: float, clock: float, out: Path) -> dict:
    """In a process of its own, as `run_scenario` is."""
    run.PhoneApp = partial(WirelessPhone, link=LINKS[link], seed=seed)
    run.Noise = partial(world.Noise, wander_hz=wander_hz)
    measured.PHONE_CLOCK_RAD_S *= clock
    folder = out / f"{link}-{seed}-wander{wander_hz}-clock{clock}"
    result = run.run_scenario(scenario, folder, seed=seed, references=out / "none")
    return {**result, "link": link, "seed": seed, "wander_hz": wander_hz, "clock": clock}


def table(results: list[dict]) -> str:
    def key(one):
        return one["scenario"], one["seed"], one["wander_hz"], one["clock"]

    usb = {key(one): one for one in results if one["link"] == "usb"}
    lines = [f"{'wander':>7}{'clock':>6}  {'link':9}{'finished':>9}{'ears dB':>9}{'vs USB':>8}{'worst':>7}{'run s':>7}"]
    groups = sorted({(r["wander_hz"], r["clock"], list(LINKS).index(r["link"])) for r in results})
    for wander_hz, clock, index in groups:
        link = list(LINKS)[index]
        mine = [r for r in results if (r["wander_hz"], r["clock"], r["link"]) == (wander_hz, clock, link)]
        finished = [r for r in mine if len(r["true_db"]) == 2]
        ears = [np.mean(list(r["true_db"].values())) for r in finished]
        change = [r["true_db"][side] - usb[key(r)]["true_db"][side] for r in finished
                  if key(r) in usb and len(usb[key(r)]["true_db"]) == 2 for side in ("left", "right")]
        lines.append(f"{wander_hz:>7}{clock:>6}  {link:9}{len(finished):>5}/{len(mine):<3}"
                     f"{np.median(ears) if ears else float('nan'):>9.1f}"
                     f"{np.median(change) if change else float('nan'):>8.1f}{min(change, default=float('nan')):>7.1f}"
                     f"{np.median([r['run_sec'] for r in mine]):>7.0f}")
    return "\n".join(lines)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--links", nargs="+", default=list(LINKS), choices=list(LINKS))
    parser.add_argument("--seeds", type=int, default=8)
    parser.add_argument("--wander", type=float, nargs="+", default=[0.01], help="the hum's pitch wander in Hz")
    parser.add_argument("--clock", type=float, nargs="+", default=[1.0], help="times the measured clock drift")
    parser.add_argument("--jobs", type=int, default=4)
    parser.add_argument("--out", type=Path, default=Path("runs/practice_wifi"))
    args = parser.parse_args()
    wanted = [(scenario, link, seed, wander_hz, clock, args.out)
              for wander_hz in args.wander for clock in args.clock for link in args.links
              for scenario in SCENARIOS for seed in range(1, args.seeds + 1)]
    with multiprocessing.get_context("spawn").Pool(args.jobs, maxtasksperchild=1) as pool:
        results = pool.starmap(one_run, wanted, chunksize=1)
    args.out.mkdir(parents=True, exist_ok=True)
    (args.out / "results.json").write_text(json.dumps(results, indent=1))
    print(table(results))


if __name__ == "__main__":
    main()
