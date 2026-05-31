# Audio Variation Generator Unity Plugin

A Unity Editor extension that bridges the SoundGen Python engine into your game development workflow.

## Features
- **Editor Window**: Generate variation packs without leaving Unity.
- **Python Bridge**: Automatically calls the backend CLI logic.
- **Smart Importer**: Syncs generated folders into `VariationPack` ScriptableObjects.
- **Lightweight Runtime**: The generated assets are standard `AudioClip`s, requiring no Python dependencies at game runtime.

## Installation

### Prerequisites
1. **Python 3.11+** must be installed on your system.
2. Install the engine dependencies:
   ```bash
   pip install -r audio-variation-generator/requirements.txt
   ```

### Via Unity Package Manager
1. Open Unity's **Package Manager**.
2. Click the **+** button and select **Add package from disk...**.
3. Select the `package.json` file in `audio-variation-generator/unity-plugin/com.variations.generator/`.

## Getting Started

### 1. Generating Variations
1. Open the generator via **Window > Audio > Variation Generator**.
2. Drag and drop your source WAV files into the list.
3. Set your **Pack Name** and **Variation Amount**.
4. Click **Generate Variation Pack**.
5. The files will be generated in `Assets/GeneratedVariations/[PackName]`.

### 2. Creating a VariationPack Asset
1. In the Project window, navigate to your generated folder.
2. Right-click the folder and select **Create > Audio > Sync Variation Pack from Folder**.
3. A `.asset` file will be created. This ScriptableObject contains references to all generated clips.

### 3. Using in Code
```csharp
public AudioVariation.Runtime.VariationPack footstepPack;
public AudioSource source;

void PlayFootstep() {
    source.PlayOneShot(footstepPack.GetRandomVariation());
}
```

## Publishing to the Unity Asset Store

If you intend to publish this plugin or a project using it to the Unity Marketplace, please refer to the detailed [Publishing & Marketing Guide](../../PUBLISHING.md) for account setup, package preparation, and professional listing templates.

## License
MIT
