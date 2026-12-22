# phone-noise-source

The phone half of the canceller: it measures tones at the microphone, records raw audio, and
can play a test tone. See [how a tone gets cancelled](../../docs/architecture.md).

To get it running for a session, use the [runbook](../../docs/runbook.md). The rest of this
page is about building and running the app itself.

[`App.js`](App.js) is the outline: it names each part and where it lives under `src/`.

```bash
npm run lint
```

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
If you are using Wi-Fi instead of `adb reverse`, paste the Mac URL printed by the phone server into the app.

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
