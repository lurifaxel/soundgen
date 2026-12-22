using System;
using System.Collections.Generic;
using System.IO;
using AudioVariation.Runtime;
using NUnit.Framework;
using UnityEditor;
using UnityEngine;

namespace AudioVariation.Editor.Tests
{
    public sealed class VariationPackTests
    {
        private const string TestRoot = "Assets/__AudioVariationTests";

        [SetUp]
        public void SetUp()
        {
            if (!AssetDatabase.IsValidFolder(TestRoot))
            {
                AssetDatabase.CreateFolder("Assets", "__AudioVariationTests");
            }
        }

        [TearDown]
        public void TearDown()
        {
            if (AssetDatabase.IsValidFolder(TestRoot))
            {
                AssetDatabase.DeleteAsset(TestRoot);
            }

            AssetDatabase.Refresh();
        }

        [Test]
        public void Normalize_UpdatesJitterAndRecentHistory()
        {
            VariationPackPlaybackSettings settings = new VariationPackPlaybackSettings
            {
                maxRecentHistory = -2,
                volumeJitterMin = 1.1f,
                volumeJitterMax = 0.9f,
                pitchJitterMin = 1.3f,
                pitchJitterMax = 1.1f,
                defaultVolume = -1f,
                defaultPitch = 0f
            };

            settings.Normalize();

            Assert.AreEqual(0, settings.maxRecentHistory);
            Assert.LessOrEqual(settings.volumeJitterMin, settings.volumeJitterMax);
            Assert.LessOrEqual(settings.pitchJitterMin, settings.pitchJitterMax);
            Assert.GreaterOrEqual(settings.defaultVolume, 0f);
            Assert.GreaterOrEqual(settings.defaultPitch, 0.01f);
        }

        [Test]
        public void SelectVariation_AvoidsImmediateRepeat()
        {
            VariationPack pack = ScriptableObject.CreateInstance<VariationPack>();
            pack.ApplyMetadata(new VariationPackMetadata
            {
                pack_name = "test_pack",
                playback = new VariationPackPlaybackMetadata
                {
                    mode = "random_no_repeat",
                    max_recent_history = 1
                }
            });

            pack.SetEntries(new[]
            {
                CreateEntry("first"),
                CreateEntry("second"),
                CreateEntry("third")
            });

            VariationPlaybackState state = new VariationPlaybackState();
            System.Random random = new System.Random(7);

            VariationSelection first = pack.SelectVariation(state, random);
            VariationSelection second = pack.SelectVariation(state, random);

            Assert.IsTrue(first.IsValid);
            Assert.IsTrue(second.IsValid);
            Assert.AreNotEqual(first.Index, second.Index);
        }

        [Test]
        public void Player_PlaysSelectedClip()
        {
            VariationPack pack = ScriptableObject.CreateInstance<VariationPack>();
            pack.SetEntries(new[]
            {
                CreateEntry("kick"),
                CreateEntry("snare")
            });

            GameObject host = new GameObject("VariationPackPlayerTest");
            try
            {
                AudioSource source = host.AddComponent<AudioSource>();
                VariationPackPlayer player = host.AddComponent<VariationPackPlayer>();
                player.Pack = pack;

                bool played = player.PlayRandom();

                Assert.IsTrue(played);
                Assert.NotNull(source.clip);
            }
            finally
            {
                UnityEngine.Object.DestroyImmediate(host);
            }
        }

        [Test]
        public void Importer_CreatesVariationPackAsset()
        {
            string folder = Path.Combine(TestRoot, Guid.NewGuid().ToString("N"));
            string absoluteFolder = VariationPackPathUtility.ToAbsolutePath(folder);
            Directory.CreateDirectory(absoluteFolder);

            string clipName = "step_01.wav";
            string clipAssetPath = Path.Combine(folder, clipName).Replace('\\', '/');
            string jsonAssetPath = Path.Combine(folder, VariationPackPathUtility.MetadataFileName).Replace('\\', '/');

            try
            {
                WriteSilentWav(Path.Combine(absoluteFolder, clipName));
                AssetDatabase.ImportAsset(clipAssetPath, ImportAssetOptions.ForceSynchronousImport);

                VariationPackMetadata metadata = new VariationPackMetadata
                {
                    pack_name = "test_import_pack",
                    category = "footstep",
                    source_files = new List<string> { clipName },
                    files = new List<VariationPackFileEntry>
                    {
                        new VariationPackFileEntry
                        {
                            path = clipName,
                            duration_ms = 100,
                            recommended_weight = 1f
                        }
                    }
                };

                File.WriteAllText(Path.Combine(absoluteFolder, VariationPackPathUtility.MetadataFileName), JsonUtility.ToJson(metadata, true));
                AssetDatabase.ImportAsset(jsonAssetPath, ImportAssetOptions.ForceSynchronousImport);

                VariationPackImportResult result = VariationPackImporter.ImportFromMetadataAssetPath(jsonAssetPath, true);

                Assert.IsTrue(result.success, result.message);
                Assert.NotNull(result.pack);
                Assert.AreEqual(1, result.importedClipCount);
                Assert.AreEqual(1, result.pack.Count);
                Assert.NotNull(result.pack.Files[0].clip);
            }
            finally
            {
                if (AssetDatabase.IsValidFolder(folder))
                {
                    AssetDatabase.DeleteAsset(folder);
                }

                AssetDatabase.Refresh();
                FileUtil.DeleteFileOrDirectory(absoluteFolder);
                FileUtil.DeleteFileOrDirectory(absoluteFolder + ".meta");
            }
        }

        private static VariationPackFileEntry CreateEntry(string clipName)
        {
            return new VariationPackFileEntry
            {
                clip = CreateClip(clipName),
                path = clipName + ".wav",
                duration_ms = 120,
                recommended_weight = 1f
            };
        }

        private static AudioClip CreateClip(string name)
        {
            AudioClip clip = AudioClip.Create(name, 64, 1, 44100, false);
            float[] samples = new float[64];
            clip.SetData(samples, 0);
            return clip;
        }

        private static void WriteSilentWav(string path)
        {
            const int sampleRate = 44100;
            const short channels = 1;
            const short bitsPerSample = 16;
            const int sampleCount = 2205;
            int byteRate = sampleRate * channels * bitsPerSample / 8;
            short blockAlign = (short)(channels * bitsPerSample / 8);
            int dataChunkSize = sampleCount * blockAlign;

            using (BinaryWriter writer = new BinaryWriter(File.Open(path, FileMode.Create, FileAccess.Write)))
            {
                writer.Write(System.Text.Encoding.ASCII.GetBytes("RIFF"));
                writer.Write(36 + dataChunkSize);
                writer.Write(System.Text.Encoding.ASCII.GetBytes("WAVE"));
                writer.Write(System.Text.Encoding.ASCII.GetBytes("fmt "));
                writer.Write(16);
                writer.Write((short)1);
                writer.Write(channels);
                writer.Write(sampleRate);
                writer.Write(byteRate);
                writer.Write(blockAlign);
                writer.Write(bitsPerSample);
                writer.Write(System.Text.Encoding.ASCII.GetBytes("data"));
                writer.Write(dataChunkSize);

                for (int i = 0; i < sampleCount; i++)
                {
                    writer.Write((short)0);
                }
            }
        }
    }
}
