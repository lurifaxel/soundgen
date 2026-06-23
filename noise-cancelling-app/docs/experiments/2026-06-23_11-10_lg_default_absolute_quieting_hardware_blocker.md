# Current Understanding: LG default absolute quieting blocker

## Snapshot
- Status: `ongoing`
- Last updated: `2026-06-23 11:10 UTC`
- Scope: the LG H870 `default` source, the canonical 180 Hz hold benchmark, and the new absolute source-only quieting target

## What We Know
- The benchmark wrapper and absolute reduction metric are in place.
- The best durable live gate so far is still the replay-selected predictive family with `relock_rounds=1`, `min_confidence_db=3.0`, `min_stability_score=0.25`, and `complex_gain=0.5625`.
- That gate can beat canonical hold reduction, but the latest replay-backed five-round benchmark still reports essentially no absolute source-only improvement.
- The current live run could not start because `JBL Flip 5` is not present in the Mac output-device list.
- The visible output devices are currently `MacBook Pro Speakers`, `BlackHole 2ch`, `Microsoft Teams Audio`, `NoMachine Audio Adapter`, and `NoMachine Microphone Adapter`.

## Main Blocker
- The intended source-output device is missing from the machine state.
- Without that source path, the absolute quieting benchmark cannot be rerun faithfully.

## What Looks Most Promising
- Reuse replay-first selection, but keep judging candidates by absolute source-only RMS reduction.
- Keep the durable predictive gate as the baseline family for now.
- Only move to a new controller family if replay shows a clear gain over the current gate.

## What Not To Do
- Do not treat the canonical-only gain as sufficient proof of real quieting.
- Do not continue live hardware validation until the source output device is restored or the experiment pair is intentionally changed.

## Next Step
- Restore the intended source device and rerun the five-round absolute quieting benchmark.
- If the device pair must change, update the README and goal contract first.
