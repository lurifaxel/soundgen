## Working Philosophy

- Prefer deterministic, repeatable workflows over interactive or ad hoc ones.
- Optimize for automatable setup, bounded runs, and concise post-run artifacts.
- Make the happy path as easy and predictable as possible so experiments cost fewer tokens and require less supervision.
- Always look for ways to simplify the harness, reduce runtime, reduce supervision, and cut token cost.
- If a task can be turned into a one-shot command, wrapper, or checklist step, do that before relying on manual oversight.
- Use the relevant test suite as the default verification step for any code change, and rerun it after edits before claiming the change is done.
- Keep experiment inputs, outputs, and calibration data explicit so future runs can be reproduced without guesswork.
- When a procedure is still noisy or manual, improve the harness or note the limitation rather than compensating with more supervision.

Keep the ideal outcome, workflow directive and milestones at the top of the README.md top of mind at all times. If plans or proposals that aren't aligned with those items surface, ask the user if they have changed their mind and if the README.md file should be updated accordingly before starting the work.

Before starting the GUI, the phone app, or any experiment run, make sure the runtime prerequisites are already in place. Use the README prerequisite sections as the source of truth and do not guess. The concrete checklist lives in `README.md` under `Prerequisites` and in `mobile/phone-noise-source/README.md` under `Prerequisites` and `Android build prerequisites`:
- For the Mac prototype / GUI / experiments: `.venv` is active, Python dependencies are installed, and the required Mac audio devices are visible.
- For the Android phone app: the supported Node version is active, `adb` and the Android SDK are on `PATH`, and USB debugging is enabled on the phone.
- For the phone-to-Mac demo path: the phone can reach the Mac server URL you plan to use (`adb reverse` with `http://127.0.0.1:8765` or a LAN URL), and the phone app is on the expected screen before any run starts.
- Use `./.venv/bin/python scripts/prepare_phone_testbed.py` as the deterministic prep step for phone/Mac demo runs. It should route the Mac output, configure `adb reverse`, start or reuse the phone server and Metro, launch the Android dev client, enable the mic meter, and verify the phone heartbeat before the actual experiment begins.
- If any prerequisite is missing, set it up before running anything; if you cannot confirm it from the README or the current shell/device state, stop and ask the user rather than assuming.

Before starting or changing an experiment, create or update a brief markdown note under `docs/experiments/` using the standard template. Keep it short, and include at least: purpose, hypothesis, setup, procedure, success criteria, artifacts, results, conclusion, and next step. After the run, update the same note with the actual outcome and the artifact paths.
Name experiment notes as `YYYY-MM-DD_HH-MM_<readable-slug>.md` using the experiment start time in UTC, with the timestamp first and the human-readable slug after it.

Whenever the active goal changes materially, or the current goal is completed, aborted, or deemed impossible, create or update a dated goal snapshot under `docs/experiments/` using the same filename style: `YYYY-MM-DD_HH-MM_<readable-slug>.md`. The goal snapshot must record the current active goal, the previous goal, and the previous goal's status (`completed`, `aborted`, or `impossible` / `blocked` as appropriate). Keep the goal snapshot short and aligned with the experiment timeline so it is easy to see which runs led to a goal change.
