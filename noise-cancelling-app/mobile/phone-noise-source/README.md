# phone-noise-source

React Native phone app that acts as the external noise source for the Mac phone-noise lab.

## Prerequisites

Before you try to run the app, make sure these are already in place:

- A supported Node version is active (`20.19.4`, `22.13.0`, `24.3.0`, or newer in those supported lines)
- `nvm` is loaded if needed and `nvm use` has been run in this folder
- The phone is connected by USB and `USB debugging` is enabled
- `adb` is on `PATH`
- If you want the common USB-reverse path, run `adb reverse tcp:8765 tcp:8765` on the Mac before pressing `Connect`
- The Mac server or measurement runner is already running before the phone tries to connect
- The phone is not chosen from the Mac GUI audio device lists; it talks to the Mac over the server URL in this app
- If you start the Mac GUI, it will also try `adb reverse tcp:8765 tcp:8765` and `adb reverse tcp:8081 tcp:8081` automatically when the phone demo starts
- If you start the Mac GUI with an attached Android phone, it will also start the phone app Metro server and open the dev-client URL so the phone lands on the app screen instead of the Expo launcher
- For a deterministic manual prep from the repo root, run `./.venv/bin/python scripts/prepare_phone_testbed.py`. It handles the Mac output route, `adb reverse`, phone server reuse/startup, Metro reuse/startup, dev-client launch, mic-meter enable, and final phone heartbeat check in one command. It can also set Android media volume with `--phone-media-volume-steps-from-min N`; that is the Android `STREAM_MUSIC` stream, not a guaranteed separate JBL hardware-volume knob.
- If you changed the phone app code, run `./.venv/bin/python scripts/reload_phone_testbed.py` first. That forces a clean Metro cache and then runs the same deterministic prep so the phone reloads the updated JS predictably.
- If you want to probe media volume directly, run `./.venv/bin/python scripts/set_phone_media_volume.py --steps-from-min N`.

## What it does

- Connects to the local Mac control server over Wi-Fi.
- Polls the current command state.
- Plays the Mac-hosted tone asset when the server tells it to play.
- Stops playback when the server sends a stop command.

## Run it

```bash
cd mobile/phone-noise-source
npm run start
```

Use a supported Node version first: `20.19.4`, `22.13.0`, `24.3.0`, or newer in those supported lines. Node `23.x` will install with warnings and is not the intended setup for this app.
This folder now includes a `.nvmrc` pinned to `22.13.0`.
If `nvm` is not already loaded in your shell, source it first with `source $HOME/.nvm/nvm.sh`, then run `nvm use`.

The app defaults to `http://127.0.0.1:8765`, which is the USB-reverse path we use with `adb reverse`.
Audio priming happens automatically when the app opens, and the `Prime audio` button is only a fallback if that automatic step fails.
If you want a different default, provide it before launch:

```bash
EXPO_PUBLIC_PHONE_LAB_SERVER_URL=http://192.168.10.154:8765 npm run start
```

For local-network HTTP to work on a real phone, install a dev/standalone build rather than relying on Expo Go.
If you are using Wi-Fi instead of `adb reverse`, paste the Mac URL printed by the measurement runner into the app.

If you are connected by USB debugging and do not want to rely on Wi-Fi, you can use adb reverse:

```bash
adb reverse tcp:8765 tcp:8765
```

Then run the Mac script with:

```bash
.venv/bin/python scripts/run_phone_noise_lab_measurement.py \
  --input-device 1 \
  --public-base-url http://127.0.0.1:8765
```

In that mode, the app should already default to `http://127.0.0.1:8765`; keep it if it is already there, or paste it once if you are using an older build.

If you want to trigger phone-side controls from code instead of tapping the app, use the helper script:

```bash
python scripts/phone_noise_lab_control.py --enable-mic-meter
python scripts/phone_noise_lab_control.py --disable-mic-meter
python scripts/phone_noise_lab_control.py --stop
```

Those commands go through the same `/api/command` path the app already polls, so they do not require UI automation.

The Mac measurement runner writes a `run_manifest.json` alongside the normal artifacts so the run directory is self-describing during debugging.

The tone source loops until the Mac sends `stop`, so a short stream ending should not be treated as the normal completion path.

For a quick flow check, the Mac runner also supports:

```bash
.venv/bin/python scripts/run_phone_noise_lab_measurement.py \
  --quick \
  --input-device 1 \
  --public-base-url http://127.0.0.1:8765
```

That defaults to roughly `0.5s` pre-tone, `2.0s` tone, and `0.5s` post-tone unless you override those values.

For a longer run that is easier to judge by ear, use:

```bash
.venv/bin/python scripts/run_phone_noise_lab_measurement.py \
  --listen \
  --input-device 1 \
  --public-base-url http://127.0.0.1:8765
```

That defaults to roughly `1.5s` pre-tone, `10.0s` tone, and `1.5s` post-tone unless you override those values.

## Android build prerequisites

Before `npx expo run:android --device` will work on macOS, install and configure:

- Android Studio
- Android SDK Platform
- Android SDK Platform-Tools
- Android SDK Build-Tools
- Android SDK Command-line Tools
- a connected Android device with `USB debugging` enabled

Expo and Gradle also need a modern Java runtime. On this machine, the bundled Android Studio JBR works:

```bash
export JAVA_HOME="/Applications/Android Studio.app/Contents/jbr/Contents/Home"
export PATH="$JAVA_HOME/bin:$PATH"
java -version
```

If `java -version` still shows `1.8.x`, the Android build will fail.

You also need the Android SDK on the default path or exported explicitly:

```bash
export ANDROID_HOME="$HOME/Library/Android/sdk"
export ANDROID_SDK_ROOT="$ANDROID_HOME"
export PATH="$ANDROID_HOME/platform-tools:$ANDROID_HOME/emulator:$ANDROID_HOME/cmdline-tools/latest/bin:$PATH"
adb devices
```

If `adb devices` is empty or `adb` is not found, Expo cannot build or install the dev client to the phone.

This app currently pins the Android Gradle wrapper to `8.14.3`. If you regenerate the native Android project, keep the wrapper in the Gradle 8 line unless you also update the React Native / Expo toolchain to one that is known to work with Gradle 9.
