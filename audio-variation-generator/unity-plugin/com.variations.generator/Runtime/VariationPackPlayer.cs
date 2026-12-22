using UnityEngine;

namespace AudioVariation.Runtime
{
    [DisallowMultipleComponent]
    [RequireComponent(typeof(AudioSource))]
    public sealed class VariationPackPlayer : MonoBehaviour
    {
        [SerializeField] private VariationPack pack;
        [SerializeField] private AudioSource targetSource;
        [SerializeField] private bool playOnStart;
        [SerializeField] private bool randomizePitchAndVolume = true;
        [SerializeField] private int randomSeed = 42;

        private VariationPlaybackState playbackState;
        private System.Random random;

        public VariationPack Pack
        {
            get => pack;
            set => pack = value;
        }

        public AudioSource TargetSource
        {
            get
            {
                if (targetSource == null)
                {
                    targetSource = GetComponent<AudioSource>();
                }

                return targetSource;
            }
        }

        private void Awake()
        {
            EnsureRuntimeState();
        }

        private void OnEnable()
        {
            EnsureRuntimeState();
        }

        private void Start()
        {
            if (playOnStart)
            {
                PlayRandom();
            }
        }

        public void ResetPlayback()
        {
            EnsureRuntimeState();
            playbackState.Reset();
        }

        public bool PlayRandom()
        {
            EnsureRuntimeState();
            if (pack == null || pack.Count == 0)
            {
                return false;
            }

            VariationSelection selection = pack.SelectVariation(playbackState, random);
            return PlaySelection(selection);
        }

        public bool PlayAtIndex(int index)
        {
            EnsureRuntimeState();
            if (pack == null)
            {
                return false;
            }

            VariationSelection selection = pack.SelectVariationAt(index, random);
            return PlaySelection(selection);
        }

        public void Stop()
        {
            AudioSource source = TargetSource;
            if (source != null)
            {
                source.Stop();
            }
        }

        private bool PlaySelection(VariationSelection selection)
        {
            if (!selection.IsValid)
            {
                return false;
            }

            AudioSource source = TargetSource;
            if (source == null)
            {
                return false;
            }

            if (randomizePitchAndVolume)
            {
                VariationPack.PlayOn(source, selection);
            }
            else
            {
                source.clip = selection.Clip;
                if (pack != null)
                {
                    source.volume = pack.Playback.defaultVolume;
                    source.pitch = pack.Playback.defaultPitch;
                }
                source.Play();
            }

            return true;
        }

        private void EnsureRuntimeState()
        {
            if (targetSource == null)
            {
                targetSource = GetComponent<AudioSource>();
            }

            if (playbackState == null)
            {
                playbackState = new VariationPlaybackState();
            }

            if (random == null)
            {
                random = new System.Random(randomSeed);
            }
        }

        private void OnValidate()
        {
            random = new System.Random(randomSeed);
            if (targetSource == null)
            {
                targetSource = GetComponent<AudioSource>();
            }
        }
    }
}
