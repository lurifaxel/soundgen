# Current Understanding: LG default absolute quieting blocker

## Snapshot
- Status: `ongoing`
- Last updated: `2026-06-23 12:42 UTC`
- Scope: the LG H870 `default` source, the canonical 180 Hz hold benchmark, and the new absolute source-only quieting target

## What We Know
- The benchmark wrapper and absolute reduction metric are in place.
- The replay selector was widened and now prefers the summary-backed `raw_window_sec=0.2`, `min_confidence_db=3.0`, `min_stability_score=0.25`, `complex_gain=0.75`, `stale_telemetry_repeat_limit=1` cell.
- The deterministic phone/Mac prep succeeds.
- The hardware benchmark aborts before the first round because `JBL Flip 5` is not visible as an audio output device.
- The current audio device list only shows `BlackHole 2ch`, `MacBook Pro Speakers`, `Microsoft Teams Audio`, `NoMachine Audio Adapter`, and `NoMachine Microphone Adapter`.
- Bluetooth still sees `JBL Flip 5` as a paired speaker at `E8:D0:3C:BB:25:8E`, but it is disconnected.
- A direct `blueutil --connect` attempt timed out.
- The candidate itself is not the immediate blocker right now.

## Main Blocker
- The immediate blocker is source-device visibility.
- The benchmark cannot start until `JBL Flip 5` is visible again or the source pair is intentionally changed.
- More algorithm search is still useful, but it is secondary until the hardware source path is restored.

## What Looks Most Promising
- Keep the replay-first selection path, but validate only after the source output device is confirmed.
- Use the current replay-selected cell as the next candidate once the JBL source is visible again.
- Keep the offline search conservative enough to avoid short-window overfit.
- Prefer a repeatable device check before starting the next benchmark.

## What Not To Do
- Do not treat the canonical-only gain as sufficient proof of real quieting.
- Do not start another LG benchmark until the JBL source is visible or the experiment pair is intentionally changed.

## Next Step
- Restore the source device visibility, then rerun the five-round benchmark on the replay-selected candidate.
- If the source device cannot be restored, change the experiment pair explicitly before the next hardware pass.
