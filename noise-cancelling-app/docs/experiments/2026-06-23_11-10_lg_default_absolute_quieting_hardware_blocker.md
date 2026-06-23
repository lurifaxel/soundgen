# Current Understanding: LG default absolute quieting blocker

## Snapshot
- Status: `ongoing`
- Last updated: `2026-06-23 13:38 UTC`
- Scope: the LG H870 `default` source, the canonical 180 Hz hold benchmark, and the new absolute source-only quieting target

## What We Know
- The benchmark wrapper and absolute reduction metric are in place.
- The replay selector was widened and now prefers the summary-backed `raw_window_sec=0.2`, `min_confidence_db=3.0`, `min_stability_score=0.25`, `complex_gain=0.75`, `stale_telemetry_repeat_limit=1` cell.
- The deterministic phone/Mac prep succeeds.
- The JBL source came back and the hardware benchmark completed.
- The current audio device list now includes `JBL Flip 5`.
- Bluetooth sees `JBL Flip 5` as connected again.
- The replay-selected candidate still does not meet the live absolute target.
- The newest five-round benchmark beat canonical by `0.527 dB` on mean final-hold reduction.
- Mean absolute source-only reduction stayed at `-4.309 dB`, which is below the hardware target.
- The latest run produced `4 / 5` positive candidate final-hold rounds.
- The earlier `0.332 dB` live result is now a historical floor, not the current best note.
- A second offline pass did not find a better family than trial-04.

## Main Blocker
- The current blocker is candidate quality, not device visibility.
- The live candidate is better than canonical, but still not enough on absolute source-only quieting.
- The current replay-selected seed is therefore not durable enough for promotion.
- The current replay-selected family is better than the older live floor, but still misses the actual quieting target.

## What Looks Most Promising
- Keep the replay-first selection path, but keep searching for a seed with better live durability.
- Use the current benchmark result as a reference point, not as a promoted seed.
- Keep the offline search conservative enough to avoid short-window overfit.
- Prefer candidates that improve both mean absolute reduction and variance.
- Treat the new replay-selected seed as the current best available live result.

## What Not To Do
- Do not treat the canonical-only gain as sufficient proof of real quieting.
- Do not promote the current replay-selected cell as a final answer.
- Do not stop at the canonical guardrail gap without checking whether a better seed is still discoverable.

## Next Step
- Search for a better offline seed using the live result as the new reference point.
- If no better seed is discoverable in the existing family, change the experiment pair explicitly before the next hardware pass.
