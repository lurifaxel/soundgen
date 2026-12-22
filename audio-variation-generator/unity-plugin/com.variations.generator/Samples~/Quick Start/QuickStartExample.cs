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
