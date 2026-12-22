using System.Collections.Generic;
using System.IO;
using AudioVariation.Runtime;
using UnityEditor;
using UnityEngine;

namespace AudioVariation.Editor
{
    /// <summary>Guided no-code workflow for creating a new sound or varying existing AudioClip assets.</summary>
    public sealed class VariationGeneratorWindow : EditorWindow
    {
        private enum SourceMode { ExistingSound, NewSound }

        private SourceMode sourceMode;
        private readonly List<AudioClip> sourceClips = new List<AudioClip>();
        private string prompt = "a short sci-fi landing impact";
        private string packName = "new_sound_variations";
        private string category = "auto";
        private int outputCount = 20;
        private float variationAmount = 0.35f;
        private int seed = 42;
        private string outputFolder = "Assets/GeneratedVariations";
        private float duration;
        private float promptInfluence = 0.3f;
        private bool loop;
        private string modelId = "eleven_text_to_sound_v2";
        private string outputFormat = "mp3_44100_128";
        private string apiKey;
        private string status = "Choose a source, then generate a pack.";
        private bool isGenerating;
        private Vector2 scroll;

        [MenuItem("Window/Audio Variation/Generate Sounds")]
        public static void ShowWindow() => GetWindow<VariationGeneratorWindow>("Generate Sounds");

        [MenuItem("Window/Audio/Variation Generator")]
        public static void ShowLegacyWindow() => ShowWindow();

        private void OnGUI()
        {
            scroll = EditorGUILayout.BeginScrollView(scroll);
            EditorGUILayout.HelpBox("Create a new sound from a text prompt, or turn an existing AudioClip into many variations. The imported VariationPack is ready to use without writing code.", MessageType.Info);

            sourceMode = (SourceMode)GUILayout.Toolbar((int)sourceMode, new[] { "Use Existing Sound", "Create New Sound" });
            EditorGUILayout.Space(6);
            if (sourceMode == SourceMode.ExistingSound) DrawExistingSource();
            else DrawNewSource();

            GUILayout.Label("Pack Settings", EditorStyles.boldLabel);
            packName = EditorGUILayout.DelayedTextField("Pack Name", packName);
            category = EditorGUILayout.TextField("Category", category);
            outputCount = EditorGUILayout.IntSlider("Variations", outputCount, 1, 100);
            variationAmount = EditorGUILayout.Slider("Variation Amount", variationAmount, 0f, 1f);
            seed = EditorGUILayout.IntField("Seed", seed);
            outputFolder = EditorGUILayout.TextField("Output Folder", outputFolder);

            GUILayout.Space(6);
            DrawSettings();
            GUILayout.Space(8);
            GUI.enabled = !isGenerating && CanGenerate();
            if (GUILayout.Button(sourceMode == SourceMode.NewSound ? "Create Sound and Generate Variations" : "Generate Variations", GUILayout.Height(36))) Generate();
            GUI.enabled = true;
            EditorGUILayout.HelpBox(status, isGenerating ? MessageType.Info : MessageType.None);
            EditorGUILayout.EndScrollView();
        }

        private void DrawExistingSource()
        {
            EditorGUILayout.LabelField("Drag one or more AudioClip assets here.", EditorStyles.wordWrappedLabel);
            for (int i = 0; i < sourceClips.Count; i++)
            {
                EditorGUILayout.BeginHorizontal();
                sourceClips[i] = (AudioClip)EditorGUILayout.ObjectField(sourceClips[i], typeof(AudioClip), false);
                if (GUILayout.Button("Remove", GUILayout.Width(64))) { sourceClips.RemoveAt(i); i--; }
                EditorGUILayout.EndHorizontal();
            }

            if (GUILayout.Button("Add AudioClip")) sourceClips.Add(null);
        }

        private void DrawNewSource()
        {
            EditorGUILayout.LabelField("Describe the sound you want. A source sound is created before variations are baked.", EditorStyles.wordWrappedLabel);
            prompt = EditorGUILayout.TextArea(prompt, GUILayout.MinHeight(52));
            duration = EditorGUILayout.Slider("Duration (0 = automatic)", duration, 0f, 30f);
            promptInfluence = EditorGUILayout.Slider("Prompt Influence", promptInfluence, 0f, 1f);
            loop = EditorGUILayout.Toggle("Loop", loop);
            modelId = EditorGUILayout.TextField("Model ID", modelId);
            outputFormat = EditorGUILayout.TextField("Output Format", outputFormat);
            apiKey = EditorGUILayout.PasswordField("ElevenLabs API Key", apiKey ?? string.Empty);
        }

        private void DrawSettings()
        {
            using (new EditorGUILayout.VerticalScope(EditorStyles.helpBox))
            {
                GUILayout.Label("Generator Settings", EditorStyles.boldLabel);
                string pythonPath = EditorGUILayout.TextField("Python", AudioVariationBridge.PythonExecutable);
                if (pythonPath != AudioVariationBridge.PythonExecutable) AudioVariationBridge.PythonExecutable = pythonPath;
                if (GUILayout.Button("Choose Python Executable"))
                {
                    string chosen = EditorUtility.OpenFilePanel("Select Python executable", "/usr/local/bin", "");
                    if (!string.IsNullOrEmpty(chosen)) AudioVariationBridge.PythonExecutable = chosen;
                }
                AudioVariationBridge.PythonScriptPath = EditorGUILayout.TextField("CLI Script", AudioVariationBridge.PythonScriptPath);
                if (GUILayout.Button("Choose CLI Script"))
                {
                    string chosen = EditorUtility.OpenFilePanel("Select audio_variation_baker/cli.py", "", "py");
                    if (!string.IsNullOrEmpty(chosen)) AudioVariationBridge.PythonScriptPath = chosen;
                }
            }
        }

        private bool CanGenerate()
        {
            return (sourceMode == SourceMode.ExistingSound && sourceClips.Exists(clip => clip != null)) ||
                   (sourceMode == SourceMode.NewSound && !string.IsNullOrWhiteSpace(prompt));
        }

        private void Generate()
        {
            if (!AudioVariationBridge.IsConfigured)
            {
                status = "Choose the CLI script first. Install the Python engine from the project repository, then select audio_variation_baker/cli.py.";
                return;
            }

            string safePackName = VariationPackPathUtility.SanitizeFileName(packName);
            string assetFolder = outputFolder.Replace('\\', '/').TrimEnd('/');
            string outputDir = Path.Combine(VariationPackPathUtility.ToAbsolutePath(assetFolder), safePackName);
            List<string> paths = new List<string>();
            foreach (AudioClip clip in sourceClips)
            {
                if (clip == null) continue;
                string assetPath = AssetDatabase.GetAssetPath(clip);
                if (!string.IsNullOrEmpty(assetPath)) paths.Add(Path.GetFullPath(assetPath));
            }

            isGenerating = true;
            status = "Generating audio. This may take a moment...";
            AudioVariationBridge.GeneratePack(paths, safePackName, category, outputCount, variationAmount, seed, outputDir,
                sourceMode == SourceMode.NewSound ? prompt : null, duration, promptInfluence, loop, modelId, outputFormat, apiKey,
                (success, message) =>
                {
                    isGenerating = false;
                    status = success ? $"Generated {safePackName}. Refreshing Unity assets..." : $"Generation failed: {message}";
                    if (success)
                    {
                        AssetDatabase.Refresh();
                        EditorApplication.delayCall += () =>
                        {
                            VariationPackImportResult result = VariationPackImporter.ImportFromFolder(assetFolder);
                            status = result.success ? $"Ready: {result.importedClipCount} clips imported. Open Window > Audio Variation > Preview." : result.message;
                            Repaint();
                        };
                    }
                    Repaint();
                });
        }
    }
}
