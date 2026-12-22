# Quick Start

This sample shows the smallest useful runtime setup for the package.

1. Import a generated `variation_pack.json` folder with **Window > Audio Variation > Setup**.
2. Add an `AudioSource` to a GameObject.
3. Add `VariationPackPlayer` to the same GameObject.
4. Assign the imported `VariationPack` asset.

## Example

```csharp
using AudioVariation.Runtime;
using UnityEngine;

public sealed class QuickStartExample : MonoBehaviour
{
    public VariationPackPlayer player;

    public void Play()
    {
        if (player != null)
        {
            player.PlayRandom();
        }
    }
}
```
