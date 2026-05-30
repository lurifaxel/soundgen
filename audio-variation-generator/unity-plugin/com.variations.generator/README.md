# Audio Variation Generator Unity Plugin

This plugin allows you to generate high-quality audio variations directly from the Unity Editor using the SoundGen Python engine.

## Prerequisites

- Python 3.11+
- Required Python libraries: `numpy`, `scipy`, `soundfile`, `librosa`, `pedalboard`, `audiomentations`.
- Run `pip install -r audio-variation-generator/requirements.txt` from the project root.

## Usage

1. Open the generator window via **Window > Audio > Variation Generator**.
2. Add your source WAV files.
3. Configure the settings (Pack Name, Amount, Seed).
4. Click **Generate Variation Pack**.
5. Once generated, right-click the output folder in the Project view and select **Create > Audio > Sync Variation Pack from Folder** to create a `VariationPack` asset.

## Architecture

- **Python Engine**: Handles the heavy lifting of DSP and variation generation.
- **C# Bridge**: Executes the Python CLI and captures output.
- **Editor UI**: Provides a user-friendly interface for sound designers.
- **ScriptableObjects**: Stores metadata and links to generated audio clips for easy use in game code.
