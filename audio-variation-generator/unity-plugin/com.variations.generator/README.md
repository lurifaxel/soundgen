# Audio Variation Generator Unity Plugin

A native Unity package for creating new sounds, generating variations, importing packs, and previewing them.

## Features
- **Native Install**: Add the package from disk or as an embedded package.
- **No-Code Generation**: Create a new sound from a text prompt or vary AudioClip assets from an editor window.
- **Guided Setup**: A setup window walks you through generation, import, and preview.
- **Auto Import**: `variation_pack.json` folders are imported into `VariationPack` assets.
- **Playback**: Use the runtime `VariationPackPlayer` component to play clips in game or in-editor.
- **Tests**: Includes Unity editor tests for playback rules and import flow.

## Installation

### Prerequisites
1. Generate a pack with the Python engine in `audio-variation-generator/`.
2. Make sure the generated folder contains `variation_pack.json` and the WAV files.

### Via Unity Package Manager
1. Open Unity's **Package Manager**.
2. Click the **+** button and select **Add package from disk...**.
3. Select the `package.json` file in `audio-variation-generator/unity-plugin/com.variations.generator/`.
4. Open **Window > Audio Variation > Setup**.

## Getting Started

### 1. Generate from Unity without coding
1. Install Python 3.11+ and the engine dependencies from the repository's `requirements.txt`.
2. Open **Window > Audio Variation > Generate Sounds**.
3. Select **Create New Sound**, enter a prompt, and provide an ElevenLabs API key.
4. Set the pack name and variation count, then click **Create Sound and Generate Variations**.
5. Select `audio_variation_baker/cli.py` when prompted. Unity imports the finished pack automatically.

To vary an existing sound, choose **Use Existing Sound** and drag one or more `AudioClip` assets into the source list.

### 2. Import an existing pack
1. Open **Window > Audio Variation > Setup**.
2. Point the folder picker at a generated pack folder.
3. Click **Import Folder**.
4. Unity creates or updates a `VariationPack` asset beside the metadata file.

### 3. Preview Playback
1. Open **Window > Audio Variation > Preview**.
2. Select the imported pack.
3. Assign a scene `AudioSource`.
4. Click **Play**, **Next**, or **Previous** to audition variations.

### 4. Optional code integration
```csharp
using AudioVariation.Runtime;
using UnityEngine;

public class FootstepExample : MonoBehaviour
{
    public VariationPack pack;
    public AudioSource source;

    public void PlayFootstep()
    {
        VariationSelection selection = pack.SelectVariation(new VariationPlaybackState(), new System.Random());
        VariationPack.PlayOn(source, selection);
    }
}
```

## Runtime Workflow

1. Generate WAV variations in Python.
2. Drop the exported folder into Unity.
3. Import the pack automatically or with the setup window.
4. Play clips with `VariationPackPlayer` or `VariationPack`.

## Sample

Import the **Quick Start** sample from Package Manager for a minimal usage example.

## License
MIT
