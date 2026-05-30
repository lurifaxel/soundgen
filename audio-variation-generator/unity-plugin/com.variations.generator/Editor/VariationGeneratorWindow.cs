using UnityEditor;
using UnityEngine;
using System.Collections.Generic;
using System.IO;

namespace AudioVariation.Editor
{
    public class VariationGeneratorWindow : EditorWindow
    {
        private List<DefaultAsset> sourceFiles = new List<DefaultAsset>();
        private string packName = "VariationPack";
        private string category = "auto";
        private int numOutputs = 20;
        private float amount = 0.35f;
        private int seed = 42;
        private string outputSubDir = "GeneratedVariations";

        [MenuItem("Window/Audio/Variation Generator")]
        public static void ShowWindow()
        {
            GetWindow<VariationGeneratorWindow>("Variation Generator");
        }

        private void OnGUI()
        {
            GUILayout.Label("Python Configuration", EditorStyles.boldLabel);
            EditorGUILayout.BeginHorizontal();
            AudioVariationBridge.PythonScriptPath = EditorGUILayout.TextField("CLI Script Path", AudioVariationBridge.PythonScriptPath);
            if (GUILayout.Button("...", GUILayout.Width(30)))
            {
                string path = EditorUtility.OpenFilePanel("Select cli.py", "", "py");
                if (!string.IsNullOrEmpty(path)) AudioVariationBridge.PythonScriptPath = path;
            }
            EditorGUILayout.EndHorizontal();

            EditorGUILayout.Space();
            GUILayout.Label("Source WAV Files", EditorStyles.boldLabel);
            for (int i = 0; i < sourceFiles.Count; i++)
            {
                GUILayout.BeginHorizontal();
                sourceFiles[i] = (DefaultAsset)EditorGUILayout.ObjectField(sourceFiles[i], typeof(DefaultAsset), false);
                if (GUILayout.Button("X", GUILayout.Width(20)))
                {
                    sourceFiles.RemoveAt(i);
                }
                GUILayout.EndHorizontal();
            }
            if (GUILayout.Button("Add Source File"))
            {
                sourceFiles.Add(null);
            }

            EditorGUILayout.Space();
            GUILayout.Label("Settings", EditorStyles.boldLabel);
            packName = EditorGUILayout.TextField("Pack Name", packName);
            category = EditorGUILayout.TextField("Category", category);
            numOutputs = EditorGUILayout.IntSlider("Number of Variations", numOutputs, 1, 100);
            amount = EditorGUILayout.Slider("Variation Amount", amount, 0f, 1f);
            seed = EditorGUILayout.IntField("Seed", seed);
            outputSubDir = EditorGUILayout.TextField("Output Folder (relative to Assets)", outputSubDir);

            EditorGUILayout.Space();
            if (GUILayout.Button("Generate Variation Pack", GUILayout.Height(40)))
            {
                Generate();
            }
        }

        private void Generate()
        {
            List<string> paths = new List<string>();
            foreach (var asset in sourceFiles)
            {
                if (asset != null)
                {
                    string path = AssetDatabase.GetAssetPath(asset);
                    paths.Add(Path.GetFullPath(path));
                }
            }

            if (paths.Count == 0)
            {
                EditorUtility.DisplayDialog("Error", "Please add at least one source WAV file.", "OK");
                return;
            }

            string exportDir = Path.Combine(Application.dataPath, outputSubDir, packName);

            AudioVariationBridge.GeneratePack(
                paths.ToArray(),
                packName,
                category,
                numOutputs,
                amount,
                seed,
                exportDir,
                (success, msg) =>
                {
                    if (success)
                    {
                        AssetDatabase.Refresh();
                        EditorUtility.DisplayDialog("Success", $"Generated variation pack in {outputSubDir}/{packName}", "OK");
                    }
                    else
                    {
                        EditorUtility.DisplayDialog("Error", $"Generation failed: {msg}", "OK");
                    }
                }
            );
        }
    }
}
