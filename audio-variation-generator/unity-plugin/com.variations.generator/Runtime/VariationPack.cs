using System;
using System.Collections.Generic;
using UnityEngine;

namespace AudioVariation.Runtime
{
    [CreateAssetMenu(fileName = "VariationPack", menuName = "Audio Variation/Variation Pack")]
    public sealed class VariationPack : ScriptableObject
    {
        [SerializeField] private string schemaVersion = "0.1";
        [SerializeField] private string packName = "VariationPack";
        [SerializeField] private string category = "auto";
        [SerializeField] private string generationMode = "baked_wav";
        [SerializeField] private List<string> sourceFiles = new List<string>();
        [SerializeField] private VariationPackPlaybackSettings playback = new VariationPackPlaybackSettings();
        [SerializeField] private List<VariationPackFileEntry> files = new List<VariationPackFileEntry>();

        public string SchemaVersion => schemaVersion;
        public string PackName => packName;
        public string Category => category;
        public string GenerationMode => generationMode;
        public IReadOnlyList<string> SourceFiles => sourceFiles;
        public IReadOnlyList<VariationPackFileEntry> Files => files;
        public VariationPackPlaybackSettings Playback => playback;
        public int Count => files.Count;

        public void ApplyMetadata(VariationPackMetadata metadata)
        {
            if (metadata == null)
            {
                return;
            }

            schemaVersion = string.IsNullOrEmpty(metadata.schema_version) ? schemaVersion : metadata.schema_version;
            packName = string.IsNullOrEmpty(metadata.pack_name) ? packName : metadata.pack_name;
            category = string.IsNullOrEmpty(metadata.category) ? category : metadata.category;
            generationMode = string.IsNullOrEmpty(metadata.generation_mode) ? generationMode : metadata.generation_mode;

            sourceFiles = metadata.source_files != null ? new List<string>(metadata.source_files) : new List<string>();
            files = metadata.files != null ? new List<VariationPackFileEntry>(metadata.files) : new List<VariationPackFileEntry>();
            playback = ConvertPlayback(metadata.playback);
        }

        public void SetEntries(IReadOnlyList<VariationPackFileEntry> entries)
        {
            files = entries != null ? new List<VariationPackFileEntry>(entries) : new List<VariationPackFileEntry>();
        }

        public AudioClip GetRandomVariation()
        {
            if (files.Count == 0)
            {
                return null;
            }

            int index = UnityEngine.Random.Range(0, files.Count);
            return files[index] != null ? files[index].clip : null;
        }

        public AudioClip GetVariationAt(int index)
        {
            if (index < 0 || index >= files.Count)
            {
                return null;
            }

            VariationPackFileEntry entry = files[index];
            return entry != null ? entry.clip : null;
        }

        public VariationSelection SelectVariation(VariationPlaybackState state, System.Random random)
        {
            if (files.Count == 0)
            {
                return default;
            }

            playback.Normalize();
            System.Random rng = random ?? new System.Random();
            VariationPlaybackState playbackState = state ?? new VariationPlaybackState();

            int index = SelectIndex(playbackState, rng);
            if (index < 0 || index >= files.Count)
            {
                return default;
            }

            VariationPackFileEntry entry = files[index];
            if (entry == null || entry.clip == null)
            {
                return default;
            }

            float volumeScale = RandomRange(rng, playback.volumeJitterMin, playback.volumeJitterMax);
            float pitchScale = RandomRange(rng, playback.pitchJitterMin, playback.pitchJitterMax);

            return new VariationSelection
            {
                Clip = entry.clip,
                Index = index,
                VolumeScale = Mathf.Max(0f, playback.defaultVolume * volumeScale),
                PitchScale = Mathf.Max(0.01f, playback.defaultPitch * pitchScale)
            };
        }

        public VariationSelection SelectVariationAt(int index, System.Random random)
        {
            if (index < 0 || index >= files.Count)
            {
                return default;
            }

            VariationPackFileEntry entry = files[index];
            if (entry == null || entry.clip == null)
            {
                return default;
            }

            playback.Normalize();
            System.Random rng = random ?? new System.Random();

            return new VariationSelection
            {
                Clip = entry.clip,
                Index = index,
                VolumeScale = Mathf.Max(0f, playback.defaultVolume * RandomRange(rng, playback.volumeJitterMin, playback.volumeJitterMax)),
                PitchScale = Mathf.Max(0.01f, playback.defaultPitch * RandomRange(rng, playback.pitchJitterMin, playback.pitchJitterMax))
            };
        }

        public static void PlayOn(AudioSource source, VariationSelection selection)
        {
            if (source == null || !selection.IsValid)
            {
                return;
            }

            source.clip = selection.Clip;
            source.volume = selection.VolumeScale;
            source.pitch = selection.PitchScale;
            source.Play();
        }

        private int SelectIndex(VariationPlaybackState state, System.Random random)
        {
            switch (playback.mode)
            {
                case VariationPlaybackMode.OrderedLoop:
                    return SelectOrderedIndex(state);
                case VariationPlaybackMode.WeightedRandom:
                    return SelectWeightedIndex(state, random);
                case VariationPlaybackMode.RandomNoRepeat:
                default:
                    return SelectRandomNoRepeatIndex(state, random);
            }
        }

        private int SelectOrderedIndex(VariationPlaybackState state)
        {
            int nextIndex = state.CurrentIndex + 1;
            if (nextIndex >= files.Count)
            {
                nextIndex = 0;
            }

            state.Record(nextIndex, playback.maxRecentHistory);
            return nextIndex;
        }

        private int SelectRandomNoRepeatIndex(VariationPlaybackState state, System.Random random)
        {
            if (files.Count == 1)
            {
                state.Record(0, playback.maxRecentHistory);
                return 0;
            }

            List<int> candidates = new List<int>(files.Count);
            for (int i = 0; i < files.Count; i++)
            {
                if (!state.ContainsRecent(i))
                {
                    candidates.Add(i);
                }
            }

            if (candidates.Count == 0)
            {
                for (int i = 0; i < files.Count; i++)
                {
                    candidates.Add(i);
                }
            }

            int chosenIndex = candidates[random.Next(candidates.Count)];
            state.Record(chosenIndex, playback.maxRecentHistory);
            return chosenIndex;
        }

        private int SelectWeightedIndex(VariationPlaybackState state, System.Random random)
        {
            float totalWeight = 0f;
            List<int> candidates = new List<int>(files.Count);
            List<float> weights = new List<float>(files.Count);

            for (int i = 0; i < files.Count; i++)
            {
                VariationPackFileEntry entry = files[i];
                if (entry == null || entry.clip == null || state.ContainsRecent(i))
                {
                    continue;
                }

                float weight = Mathf.Max(0f, entry.recommended_weight);
                if (weight <= 0f)
                {
                    continue;
                }

                candidates.Add(i);
                weights.Add(weight);
                totalWeight += weight;
            }

            if (candidates.Count == 0)
            {
                return SelectRandomNoRepeatIndex(state, random);
            }

            float roll = (float)random.NextDouble() * totalWeight;
            float runningWeight = 0f;
            for (int i = 0; i < candidates.Count; i++)
            {
                runningWeight += weights[i];
                if (roll <= runningWeight)
                {
                    int chosenIndex = candidates[i];
                    state.Record(chosenIndex, playback.maxRecentHistory);
                    return chosenIndex;
                }
            }

            int fallbackIndex = candidates[candidates.Count - 1];
            state.Record(fallbackIndex, playback.maxRecentHistory);
            return fallbackIndex;
        }

        private static VariationPackPlaybackSettings ConvertPlayback(VariationPackPlaybackMetadata metadata)
        {
            VariationPackPlaybackSettings settings = new VariationPackPlaybackSettings();
            if (metadata == null)
            {
                settings.Normalize();
                return settings;
            }

            settings.mode = ParseMode(metadata.mode);
            settings.maxRecentHistory = metadata.max_recent_history;

            if (metadata.volume_jitter != null && metadata.volume_jitter.Length >= 2)
            {
                settings.volumeJitterMin = metadata.volume_jitter[0];
                settings.volumeJitterMax = metadata.volume_jitter[1];
            }

            if (metadata.pitch_jitter != null && metadata.pitch_jitter.Length >= 2)
            {
                settings.pitchJitterMin = metadata.pitch_jitter[0];
                settings.pitchJitterMax = metadata.pitch_jitter[1];
            }

            settings.Normalize();
            return settings;
        }

        private static VariationPlaybackMode ParseMode(string mode)
        {
            if (string.IsNullOrEmpty(mode))
            {
                return VariationPlaybackMode.RandomNoRepeat;
            }

            string normalized = mode.Trim().ToLowerInvariant();
            if (normalized == "ordered_loop")
            {
                return VariationPlaybackMode.OrderedLoop;
            }

            if (normalized == "weighted_random")
            {
                return VariationPlaybackMode.WeightedRandom;
            }

            return VariationPlaybackMode.RandomNoRepeat;
        }

        private static float RandomRange(System.Random random, float min, float max)
        {
            if (Math.Abs(max - min) < 0.0001f)
            {
                return min;
            }

            return min + (float)random.NextDouble() * (max - min);
        }
    }
}
