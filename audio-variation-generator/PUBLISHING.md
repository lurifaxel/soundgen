# Unity Asset Store: Publishing & Marketing Guide

This guide covers everything you need to know to take the **Audio Variation Generator** from this repository and publish it as a commercial product on the Unity Asset Store.

---

## 1. Creating Your Publisher Account

Before you can sell assets, you need to register as a Unity Publisher.

1.  **Unity ID**: Ensure you have a standard Unity ID.
2.  **Publisher Portal**: Go to [publisher.unity.com](https://publisher.unity.com/).
3.  **Registration**: Click "Get Started" and fill out your business profile.
    - *Tip*: If you are an individual, use your own name as the "Company Name".
4.  **Payout Information**: Set up your payment method (PayPal or Bank Transfer) under the **Payouts** tab. You must complete the tax interview before you can receive earnings.

---

## 2. Preparing the Package

Unity requires packages to follow a specific structure for the Asset Store.

1.  **Isolate the Plugin**: The code for the plugin is located in `audio-variation-generator/unity-plugin/com.variations.generator/`.
2.  **Project Alignment**: Open a fresh Unity project (2021.3 LTS recommended) and import this folder into your `Assets` directory.
3.  **Clean Dependencies**: Ensure no local paths or absolute machine-specific strings are hardcoded. (The `AudioVariationBridge.cs` is already designed to handle this via the UI).

---

## 3. Uploading via Asset Store Tools

You cannot upload files directly through the website; you must use the official Unity tool.

1.  **Download Tools**: Get the [Asset Store Tools](https://assetstore.unity.com/packages/tools/utilities/asset-store-tools-115) from the Asset Store and import them into your project.
2.  **Create Package Draft**:
    - Go to the [Publisher Portal](https://publisher.unity.com/).
    - Click **Packages** > **Create New Package**.
    - Fill in the basic info (Title, Category: *Tools/Audio*).
3.  **Package Validator**: In Unity, go to **Asset Store Tools** > **Package Validator**. Select your folder and fix any errors (mostly missing .meta files or naming issues).
4.  **Upload**: Go to **Asset Store Tools** > **Package Uploader**. Select your draft from the dropdown, select the `com.variations.generator` folder, and click **Upload**.

---

## 4. Marketing Copy (Listing Details)

Use the following professional copy to maximize conversions.

### **Product Title**
**SoundGen: Dynamic Audio Variation Engine**

### **Short Description**
*Turn 1 sound into 100. A Python-powered DSP bridge for generating high-quality, game-ready audio variations directly in the Unity Editor.*

### **Long Description**
**Stop the Repetition.**
Players notice when they hear the exact same footstep or impact sound over and over. **SoundGen** solves the "repetition fatigue" problem by bringing studio-grade Digital Signal Processing (DSP) into your Unity workflow.

Instead of manually editing WAV files in an external DAW, SoundGen uses a powerful Python backend to "bake" dozens of transient-perfect variations from a single source file.

**Key Technology**
Unlike simple random pitch-shifting, SoundGen uses sophisticated algorithms (including Spotify’s `pedalboard` and `audiomentations`) to apply subtle spectral tilt, EQ jitter, micro-timing variations, and transient sharpening. The result is a pack of sounds that feel like different "takes" of the same object, preserving the identity of your original sound while providing the variety your game needs.

**Remote Generation Integration**
Don't have a source sound yet? Use the integrated Text-to-Audio bridge to generate high-quality sound effects from simple prompts (e.g., "heavy stone door sliding") and immediately generate a variation pack from the result.

### **Features**
*   **Editor-Integrated Workflow**: Generate, audition, and manage variations without leaving Unity.
*   **High-Quality DSP**: Uses industry-standard libraries for professional-sounding results.
*   **Multi-Format Support**: Works with WAV, MP3, OGG, and FLAC.
*   **Smart Evaluation UI**: A dedicated review window with auto-play looping to quickly audit your generated packs.
*   **Seed-Based Logic**: 100% reproducible results for consistent version control.
*   **Lightweight Runtime**: Generated variations are standard `AudioClip` assets. No Python needed at game runtime.
*   **VariationPack System**: Custom ScriptableObjects to easily reference and play variations in C#.

---

## 5. Pricing & Category Advice

*   **Category**: Tools > Audio
*   **Recommended Price**: $15 - $25 (Early Access / POC phase).
*   **Keywords**: audio, variation, sound design, dsp, generator, sound effects, foley.
