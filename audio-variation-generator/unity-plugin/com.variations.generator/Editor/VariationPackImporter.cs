using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using AudioVariation.Runtime;
using UnityEditor;
using UnityEngine;

namespace AudioVariation.Editor
{
    public sealed class VariationPackImportResult
    {
        public bool success;
        public string message;
        public string metadataAssetPath;
        public string packAssetPath;
        public VariationPack pack;
        public int importedClipCount;
    }

    public static class VariationPackPathUtility
    {
        public const string MetadataFileName = "variation_pack.json";

        public static string NormalizeAssetPath(string path)
        {
            return string.IsNullOrEmpty(path) ? string.Empty : path.Replace('\\', '/');
        }

        public static string GetPackAssetPath(string metadataAssetPath, string packName)
        {
            string folderPath = NormalizeAssetPath(Path.GetDirectoryName(metadataAssetPath));
            return NormalizeAssetPath(Path.Combine(folderPath, SanitizeFileName(packName) + ".asset"));
        }

        public static string SanitizeFileName(string value)
        {
            if (string.IsNullOrEmpty(value))
            {
                return "VariationPack";
            }

            char[] invalidChars = Path.GetInvalidFileNameChars();
            return new string(value.Select(ch => invalidChars.Contains(ch) ? '_' : ch).ToArray()).Trim();
        }

        public static string ToAssetPath(string absolutePath)
        {
            if (string.IsNullOrEmpty(absolutePath))
            {
                return string.Empty;
            }

            string normalized = Path.GetFullPath(absolutePath).Replace('\\', '/');
            string projectRoot = Path.GetFullPath(Path.Combine(Application.dataPath, "..")).Replace('\\', '/');
            string assetsRoot = Application.dataPath.Replace('\\', '/');

            if (!normalized.StartsWith(projectRoot, StringComparison.OrdinalIgnoreCase))
            {
                return string.Empty;
            }

            if (normalized.StartsWith(assetsRoot, StringComparison.OrdinalIgnoreCase))
            {
                return "Assets" + normalized.Substring(assetsRoot.Length);
            }

            return string.Empty;
        }

        public static string ToAbsolutePath(string assetPath)
        {
            if (string.IsNullOrEmpty(assetPath))
            {
                return string.Empty;
            }

            string normalized = NormalizeAssetPath(assetPath);
            string projectRoot = Path.GetFullPath(Path.Combine(Application.dataPath, ".."));
            return Path.GetFullPath(Path.Combine(projectRoot, normalized));
        }
    }

    public static class VariationPackImporter
    {
        private static bool isImporting;

        [MenuItem("Assets/Audio Variation/Import Variation Pack From Folder", true)]
        private static bool ValidateImportFromSelection()
        {
            return Selection.activeObject != null && AssetDatabase.IsValidFolder(AssetDatabase.GetAssetPath(Selection.activeObject));
        }

        [MenuItem("Assets/Audio Variation/Import Variation Pack From Folder")]
        private static void ImportFromSelection()
        {
            string folderPath = AssetDatabase.GetAssetPath(Selection.activeObject);
            ImportFromFolder(folderPath);
        }

        public static VariationPackImportResult ImportFromFolder(string folderAssetPath)
        {
            string normalizedFolderPath = VariationPackPathUtility.NormalizeAssetPath(folderAssetPath);
            if (string.IsNullOrEmpty(normalizedFolderPath))
            {
                return Failure("No folder was provided.", normalizedFolderPath);
            }

            string absoluteFolderPath = VariationPackPathUtility.ToAbsolutePath(normalizedFolderPath);
            if (!Directory.Exists(absoluteFolderPath))
            {
                return Failure($"Folder not found: {normalizedFolderPath}", normalizedFolderPath);
            }

            string metadataAbsolutePath = Directory.GetFiles(absoluteFolderPath, VariationPackPathUtility.MetadataFileName, SearchOption.AllDirectories)
                .FirstOrDefault();

            if (string.IsNullOrEmpty(metadataAbsolutePath))
            {
                return Failure($"No {VariationPackPathUtility.MetadataFileName} file was found in {normalizedFolderPath}.", normalizedFolderPath);
            }

            string metadataAssetPath = VariationPackPathUtility.ToAssetPath(metadataAbsolutePath);
            if (string.IsNullOrEmpty(metadataAssetPath))
            {
                return Failure("The selected folder must be inside the Unity project Assets folder.", normalizedFolderPath);
            }

            return ImportFromMetadataAssetPath(metadataAssetPath, true);
        }

        public static VariationPackImportResult ImportFromMetadataAssetPath(string metadataAssetPath, bool saveAssets)
        {
            if (isImporting)
            {
                return Failure("An import is already running.", metadataAssetPath);
            }

            isImporting = true;
            try
            {
                string normalizedMetadataPath = VariationPackPathUtility.NormalizeAssetPath(metadataAssetPath);
                if (string.IsNullOrEmpty(normalizedMetadataPath) || !File.Exists(VariationPackPathUtility.ToAbsolutePath(normalizedMetadataPath)))
                {
                    return Failure($"Metadata file not found: {normalizedMetadataPath}", normalizedMetadataPath);
                }

                string json = File.ReadAllText(VariationPackPathUtility.ToAbsolutePath(normalizedMetadataPath));
                VariationPackMetadata metadata = JsonUtility.FromJson<VariationPackMetadata>(json);
                if (metadata == null)
                {
                    return Failure($"Unable to parse variation pack metadata at {normalizedMetadataPath}.", normalizedMetadataPath);
                }

                string packAssetPath = VariationPackPathUtility.GetPackAssetPath(normalizedMetadataPath, metadata.pack_name);

                List<VariationPackFileEntry> entries = BuildEntries(metadata, normalizedMetadataPath);
                VariationPack pack = AssetDatabase.LoadAssetAtPath<VariationPack>(packAssetPath);
                bool created = false;

                if (pack == null)
                {
                    pack = ScriptableObject.CreateInstance<VariationPack>();
                    AssetDatabase.CreateAsset(pack, packAssetPath);
                    created = true;
                }

                pack.ApplyMetadata(metadata);
                pack.SetEntries(entries);
                EditorUtility.SetDirty(pack);

                if (saveAssets)
                {
                    AssetDatabase.SaveAssets();
                }

                string action = created ? "Created" : "Updated";
                return new VariationPackImportResult
                {
                    success = true,
                    message = $"{action} variation pack at {packAssetPath}",
                    metadataAssetPath = normalizedMetadataPath,
                    packAssetPath = packAssetPath,
                    pack = pack,
                    importedClipCount = entries.Count
                };
            }
            catch (Exception ex)
            {
                return Failure(ex.Message, metadataAssetPath);
            }
            finally
            {
                isImporting = false;
            }
        }

        public static List<VariationPackImportResult> ImportAllFromAssets(IEnumerable<string> assetPaths)
        {
            List<VariationPackImportResult> results = new List<VariationPackImportResult>();
            if (assetPaths == null)
            {
                return results;
            }

            foreach (string assetPath in assetPaths)
            {
                if (!string.IsNullOrEmpty(assetPath) && assetPath.EndsWith(VariationPackPathUtility.MetadataFileName, StringComparison.OrdinalIgnoreCase))
                {
                    results.Add(ImportFromMetadataAssetPath(assetPath, false));
                }
            }

            AssetDatabase.SaveAssets();
            return results;
        }

        private static List<VariationPackFileEntry> BuildEntries(VariationPackMetadata metadata, string metadataAssetPath)
        {
            List<VariationPackFileEntry> entries = new List<VariationPackFileEntry>();
            if (metadata.files == null)
            {
                return entries;
            }

            string folderPath = VariationPackPathUtility.NormalizeAssetPath(Path.GetDirectoryName(metadataAssetPath));
            foreach (VariationPackFileEntry fileEntry in metadata.files)
            {
                if (fileEntry == null || string.IsNullOrEmpty(fileEntry.path))
                {
                    continue;
                }

                string clipAssetPath = VariationPackPathUtility.NormalizeAssetPath(Path.Combine(folderPath, fileEntry.path));
                AudioClip clip = AssetDatabase.LoadAssetAtPath<AudioClip>(clipAssetPath);
                if (clip == null)
                {
                    continue;
                }

                entries.Add(new VariationPackFileEntry
                {
                    clip = clip,
                    path = fileEntry.path,
                    duration_ms = fileEntry.duration_ms,
                    recommended_weight = fileEntry.recommended_weight
                });
            }

            return entries;
        }

        private static VariationPackImportResult Failure(string message, string metadataAssetPath)
        {
            return new VariationPackImportResult
            {
                success = false,
                message = message,
                metadataAssetPath = metadataAssetPath
            };
        }

    }

    internal sealed class VariationPackAutoImporter : AssetPostprocessor
    {
        private static void OnPostprocessAllAssets(
            string[] importedAssets,
            string[] deletedAssets,
            string[] movedAssets,
            string[] movedFromAssetPaths)
        {
            if (importedAssets == null || importedAssets.Length == 0)
            {
                return;
            }

            List<string> packAssets = new List<string>();
            foreach (string importedAsset in importedAssets)
            {
                if (!string.IsNullOrEmpty(importedAsset) && importedAsset.EndsWith(VariationPackPathUtility.MetadataFileName, StringComparison.OrdinalIgnoreCase))
                {
                    packAssets.Add(importedAsset);
                }
            }

            if (packAssets.Count == 0)
            {
                return;
            }

            VariationPackImporter.ImportAllFromAssets(packAssets);
        }
    }
}
