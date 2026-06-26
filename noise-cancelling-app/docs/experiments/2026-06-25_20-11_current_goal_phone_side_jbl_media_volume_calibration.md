# Current Goal: Implement a phone-side JBL/media-volume calibration command for the ANC testbed.

## Objective
Implement a phone-side JBL/media-volume calibration command for the ANC testbed.

## Metric
Goal: make the Android phone able to reset and set its media volume to a repeatable step count, so JBL Flip 5 source loudness can be controlled more deterministically when the phone is connected to the speaker.

## Boundary
Scope:

Add a command exposed through the existing phone command/server path, similar to the existing tone and mic-meter commands.

The command should support:

{
  "type": "set_media_volume_steps_from_min",
  "steps": 10,
  "settle_ms": 100
}

Expected behavior on Android:

1. Get AudioManager.
2. Target AudioManager.STREAM_MUSIC.
3. Read and report:
   - current media volume index
   - max media volume index
   - min media volume index if available on the Android API level, otherwise assume 0
4. Set media volume to minimum.
5. Raise media volume by steps, clamped to [min, max].
6. Wait briefly after changes.
7. Read back final media volume index.
8. Return a structured result to the Mac/server.

Prefer direct API calls over simulated key events:

audioManager.setStreamVolume(AudioManager.STREAM_MUSIC, targetIndex, 0)

Only fall back to volume key events if direct setting fails or is unavailable.

Add a Mac-side helper script, for example:

./.venv/bin/python scripts/set_phone_media_volume.py --steps-from-min 10

It should:

1. Ensure the phone server is reachable.
2. Send the command to the phone.
3. Print the returned volume report.
4. Exit non-zero if the command fails or the phone does not confirm the expected final index.

The returned JSON should include at least:

{
  "ok": true,
  "stream": "STREAM_MUSIC",
  "requested_steps_from_min": 10,
  "min_volume": 0,
  "max_volume": 15,
  "initial_volume": 7,
  "target_volume": 10,
  "final_volume": 10,
  "method": "AudioManager.setStreamVolume"
}

Integrate it into the existing prep/calibration flow without changing the core ANC algorithm.

Recommended integration:

- Add optional flags to scripts/prepare_phone_testbed.py:

--phone-media-volume-steps-from-min 10
--skip-phone-media-volume-calibration

- When enabled, run this after phone heartbeat/mic-meter readiness is confirmed.
- Record the result as a setup step named phone_media_volume.
- Include the report in setup_report.json.

Also update any top-level experiment wrapper that calls prepare_phone_testbed.py so it can pass through this setting.

Acceptance criteria:

1. The command works on the attached Android phone when the phone app is foregrounded and connected to the server.
2. A one-shot script can set media volume to N steps from minimum and print a JSON report.
3. The prep script can optionally run the calibration and store the result.
4. Existing tests still pass.
5. Add or update tests for command parsing and result shape where practical.
6. Documentation says clearly that this controls Android media volume, not a guaranteed separate JBL-internal hardware volume.
7. Documentation explains that Bluetooth absolute volume may synchronize this with the JBL Flip 5, but acoustic verification is still required.

Do not claim direct JBL hardware-volume control unless the implementation proves it on the device.
