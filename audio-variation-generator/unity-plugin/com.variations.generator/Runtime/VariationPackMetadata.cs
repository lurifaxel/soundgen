using System;
using System.Collections.Generic;
using UnityEngine;

namespace AudioVariation.Runtime
{
    public enum VariationPlaybackMode
    {
        RandomNoRepeat = 0,
        WeightedRandom = 1,
        OrderedLoop = 2
    }

    [Serializable]
    public sealed class VariationPackMetadata
    {
        public string schema_version = "0.1";
        public string pack_name = "VariationPack";
        public string category = "auto";
        public string generation_mode = "baked_wav";
        public List<string> source_files = new List<string>();
        public List<VariationPackFileEntry> files = new List<VariationPackFileEntry>();
        public VariationPackPlaybackMetadata playback = new VariationPackPlaybackMetadata();
    }

    [Serializable]
    public sealed class VariationPackFileEntry
    {
        public AudioClip clip;
        public string path;
        public int duration_ms;
        public float recommended_weight = 1f;
    }

    [Serializable]
    public sealed class VariationPackPlaybackMetadata
    {
        public string mode = "random_no_repeat";
        public int max_recent_history = 3;
        public float[] volume_jitter = { 0.96f, 1.04f };
        public float[] pitch_jitter = { 0.98f, 1.02f };
    }

    [Serializable]
    public sealed class VariationPackPlaybackSettings
    {
        public VariationPlaybackMode mode = VariationPlaybackMode.RandomNoRepeat;
        public int maxRecentHistory = 3;
        public float volumeJitterMin = 0.96f;
        public float volumeJitterMax = 1.04f;
        public float pitchJitterMin = 0.98f;
        public float pitchJitterMax = 1.02f;
        public float defaultVolume = 1f;
        public float defaultPitch = 1f;

        public void Normalize()
        {
            if (maxRecentHistory < 0)
            {
                maxRecentHistory = 0;
            }

            if (volumeJitterMin > volumeJitterMax)
            {
                float temp = volumeJitterMin;
                volumeJitterMin = volumeJitterMax;
                volumeJitterMax = temp;
            }

            if (pitchJitterMin > pitchJitterMax)
            {
                float temp = pitchJitterMin;
                pitchJitterMin = pitchJitterMax;
                pitchJitterMax = temp;
            }

            defaultVolume = UnityEngine.Mathf.Max(0f, defaultVolume);
            defaultPitch = UnityEngine.Mathf.Max(0.01f, defaultPitch);
        }
    }

    public struct VariationSelection
    {
        public AudioClip Clip;
        public int Index;
        public float VolumeScale;
        public float PitchScale;

        public bool IsValid => Clip != null && Index >= 0;
    }
}
