# Noise Cancelling App

Goal: Create a Mac + phone setup that can play controlled noise from the phone, cancel it from the Mac, and save repeatable measurement artifacts.

## POC instructions

Start with a split system:

- `mobile/phone-noise-source/`: React Native app that acts as the external noise source
- `src/`, `scripts/`, `tests/`: MacBook Python control, measurement, and cancellation logic
- `protocol/`: shared JSON command and artifact schemas

The first milestone is measurement-only. Be able to:

1. Start a local Mac control server.
2. Connect the phone app to it over Wi-Fi.
3. Tell the phone to play a 120 Hz tone.
4. Record the Mac microphone while the phone tone is playing.
5. Save config, command log, mic WAV, report JSON, and a summary chart.

Once that works, move on to cancellation on the Mac against the phone source. The long-term goal is still meaningful noise reduction in a repeatable local setup, with the React Native app becoming the phone-side product direction later.
