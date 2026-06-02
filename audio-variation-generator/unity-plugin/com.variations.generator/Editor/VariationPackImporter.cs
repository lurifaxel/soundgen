using UnityEditor;
using UnityEngine;
using System.IO;
using System.Collections.Generic;
using AudioVariation.Runtime;

namespace AudioVariation.Editor
{
    public static class VariationPackImporter
    {
        [MenuItem("Assets/Create/Audio/Sync Variation Pack from Folder", true)]
        private static bool ValidateSync()
        {
            if (Selection.activeObject == null) return false;
            string path = AssetDatabase.GetAssetPath(Selection.activeObject);
            return Directory.Exists(path);
        }

        [MenuItem("Assets/Create/Audio/Sync Variation Pack from Folder")]
        public static void SyncPack()
        {
            string folderPath = AssetDatabase.GetAssetPath(Selection.activeObject);
            string jsonPath = Path.Combine(folderPath, "variation_pack.json");

            if (!File.Exists(jsonPath))
            {
                Debug.LogError($"No variation_pack.json found in {folderPath}");
                return;
            }

            string json = File.ReadAllText(jsonPath);
            PackMetadata meta = JsonUtility.FromJson<PackMetadata>(json);

            VariationPack pack = ScriptableObject.CreateInstance<VariationPack>();
            pack.packName = meta.pack_name;
            pack.category = meta.category;

            foreach (var fileMeta in meta.files)
            {
                string clipPath = Path.Combine(folderPath, fileMeta.path);
                AudioClip clip = AssetDatabase.LoadAssetAtPath<AudioClip>(clipPath);
                if (clip != null)
                {
                    pack.variations.Add(new VariationPack.VariationEntry
                    {
                        clip = clip,
                        recommended_weight = fileMeta.recommended_weight
                    });
                }
            }

            string assetPath = Path.Combine(folderPath, meta.pack_name + ".asset");
            AssetDatabase.CreateAsset(pack, assetPath);
            AssetDatabase.SaveAssets();

            Debug.Log($"Successfully synced variation pack: {assetPath}");
        }

        [System.Serializable]
        private class PackMetadata
        {
            public string pack_name;
            public string category;
            public List<FileMetadata> files;
        }

        [System.Serializable]
        private class FileMetadata
        {
            public string path;
            public float recommended_weight;
        }
    }
}
