using UnityEngine;
using AudioVariation.Runtime;

public class SpaceshipAudio : MonoBehaviour
{
    [Header("Dependencies")]
    public SpaceshipController controller;
    public AudioSource thrustSource;
    public AudioSource impactSource;

    [Header("Variation Packs")]
    public VariationPack thrustPack;
    public VariationPack impactPack;

    private void Start()
    {
        if (thrustSource != null)
        {
            thrustSource.loop = true;
            thrustSource.playOnAwake = false;
        }
    }

    private void Update()
    {
        if (controller == null) return;

        // Thruster Sound Logic
        if (controller.IsThrusting)
        {
            if (!thrustSource.isPlaying && thrustPack != null)
            {
                thrustSource.clip = thrustPack.GetRandomVariation();
                thrustSource.Play();
            }
        }
        else
        {
            if (thrustSource.isPlaying)
            {
                thrustSource.Stop();
            }
        }
    }

    private void OnCollisionEnter2D(Collision2D collision)
    {
        if (impactSource != null && impactPack != null)
        {
            impactSource.PlayOneShot(impactPack.GetRandomVariation());
        }
    }
}
