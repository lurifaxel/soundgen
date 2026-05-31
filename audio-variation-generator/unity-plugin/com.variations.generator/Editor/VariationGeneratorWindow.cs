using UnityEditor;
using UnityEngine;
using System.Collections.Generic;
using System.IO;
using System.Linq;

namespace AudioVariation.Editor
{
    public class VariationGeneratorWindow : EditorWindow
    {
        private enum Mode { LocalFiles, RemoteText }
        private Mode currentMode = Mode.LocalFiles;

        private List<Object> sourceFiles = new List<Object>();
        private string packName = "VariationPack";
        private string category = "auto";
        private int numOutputs = 20;
        private float amount = 0.35f;
        private int seed = 42;
        private string outputSubDir = "GeneratedVariations";

        // Remote Settings
        private string remotePrompt = "";
        private float remoteDuration = 0f;
        private float remoteInfluence = 0.3f;
        private bool showAdvancedRemote = false;

        // Evaluation State
        private bool showEvaluation = false;
        private string evaluationPath = "";
        private List<string> variationPaths = new List<string>();
        private int currentIndex = -1;
        private bool autoPlay = false;
        private float playInterval = 1.0f;
        private double lastPlayTime = 0;

        [MenuItem("Window/Audio/Variation Generator")]
        public static void ShowWindow()
        {
            GetWindow<VariationGeneratorWindow>("Variation Generator");
        }

        private void OnEnable()
        {
            EditorApplication.update += OnUpdate;
        }

        private void OnDisable()
        {
            EditorApplication.update -= OnUpdate;
        }

        private void OnUpdate()
        {
            if (autoPlay && currentIndex != -1)
            {
                if (EditorApplication.timeSinceStartup - lastPlayTime > playInterval)
                {
                    if (!EditorAudioUtil.IsClipPlaying())
                    {
                        NextVariation();
                    }
                }
            }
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
            currentMode = (Mode)GUILayout.Toolbar((int)currentMode, new string[] { "Local Files", "Generate from Text" });

            EditorGUILayout.Space();
            if (currentMode == Mode.LocalFiles)
            {
                DrawLocalFilesUI();
            }
            else
            {
                DrawRemoteTextUI();
            }

            EditorGUILayout.Space();
            GUILayout.Label("General Settings", EditorStyles.boldLabel);
            packName = EditorGUILayout.TextField("Pack Name", packName);
            category = EditorGUILayout.TextField("Category", category);
            numOutputs = EditorGUILayout.IntSlider("Number of Variations", numOutputs, 1, 100);
            amount = EditorGUILayout.Slider("Variation Amount", amount, 0f, 1f);
            seed = EditorGUILayout.IntField("Seed", seed);
            outputSubDir = EditorGUILayout.TextField("Output Folder (relative to Assets)", outputSubDir);

            EditorGUILayout.Space();
            string btnLabel = currentMode == Mode.LocalFiles ? "Generate Variation Pack" : "Generate Remote & variations";
            if (GUILayout.Button(btnLabel, GUILayout.Height(40)))
            {
                Generate();
            }

            EditorGUILayout.Space();
            DrawEvaluationUI();
        }

        private void DrawLocalFilesUI()
        {
            GUILayout.Label("Source Audio Files (WAV, MP3, OGG, FLAC)", EditorStyles.boldLabel);
            for (int i = 0; i < sourceFiles.Count; i++)
            {
                GUILayout.BeginHorizontal();
                sourceFiles[i] = EditorGUILayout.ObjectField(sourceFiles[i], typeof(Object), false);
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
        }

        private void DrawRemoteTextUI()
        {
            GUILayout.Label("Text Prompt", EditorStyles.boldLabel);
            remotePrompt = EditorGUILayout.TextField("Prompt", remotePrompt);

            showAdvancedRemote = EditorGUILayout.Foldout(showAdvancedRemote, "Advanced Settings", true);
            if (showAdvancedRemote)
            {
                remoteDuration = EditorGUILayout.Slider("Duration (0=auto)", remoteDuration, 0f, 30f);
                remoteInfluence = EditorGUILayout.Slider("Prompt Influence", remoteInfluence, 0f, 1f);
            }
        }

        private void DrawEvaluationUI()
        {
            showEvaluation = EditorGUILayout.Foldout(showEvaluation, "Review & Evaluation", true);
            if (showEvaluation)
            {
                EditorGUILayout.BeginHorizontal();
                evaluationPath = EditorGUILayout.TextField("Review Folder", evaluationPath);
                if (GUILayout.Button("...", GUILayout.Width(30)))
                {
                    string path = EditorUtility.OpenFolderPanel("Select Variation Folder", "Assets", "");
                    if (!string.IsNullOrEmpty(path))
                    {
                        if (path.StartsWith(Application.dataPath))
                        {
                            evaluationPath = "Assets" + path.Substring(Application.dataPath.Length);
                            LoadVariations();
                        }
                        else
                        {
                            EditorUtility.DisplayDialog("Error", "Folder must be inside the project Assets.", "OK");
                        }
                    }
                }
                if (GUILayout.Button("Load", GUILayout.Width(50))) LoadVariations();
                EditorGUILayout.EndHorizontal();

                if (variationPaths.Count > 0)
                {
                    EditorGUILayout.Space();
                    GUILayout.BeginVertical(EditorStyles.helpBox);
                    string currentName = currentIndex != -1 ? Path.GetFileName(variationPaths[currentIndex]) : "None";
                    GUILayout.Label($"Playing [{currentIndex + 1}/{variationPaths.Count}]: {currentName}", EditorStyles.miniBoldLabel);

                    GUILayout.BeginHorizontal();
                    if (GUILayout.Button("Prev")) PrevVariation();
                    if (GUILayout.Button("Play")) PlayCurrent();
                    if (GUILayout.Button("Stop")) StopPlayback();
                    if (GUILayout.Button("Next")) NextVariation();
                    GUILayout.EndHorizontal();

                    GUILayout.BeginHorizontal();
                    autoPlay = EditorGUILayout.Toggle("Auto-play Loop", autoPlay);
                    playInterval = EditorGUILayout.Slider("Interval (sec)", playInterval, 0.1f, 5.0f);
                    GUILayout.EndHorizontal();

                    if (GUILayout.Button("DELETE CURRENT VARIATION", GUILayout.Height(25)))
                    {
                        DeleteCurrent();
                    }
                    GUILayout.EndVertical();

                    EditorGUILayout.Space();
                    GUILayout.Label("Variation List", EditorStyles.boldLabel);
                    for (int i = 0; i < variationPaths.Count; i++)
                    {
                        GUILayout.BeginHorizontal();
                        if (currentIndex == i) GUILayout.Label("▶", GUILayout.Width(15));
                        else GUILayout.Label(" ", GUILayout.Width(15));

                        if (GUILayout.Button(Path.GetFileName(variationPaths[i]), EditorStyles.label))
                        {
                            currentIndex = i;
                            PlayCurrent();
                        }
                        if (GUILayout.Button("X", GUILayout.Width(20)))
                        {
                            DeleteVariationAt(i);
                        }
                        GUILayout.EndHorizontal();
                    }
                }
            }
        }

        private void LoadVariations()
        {
            if (string.IsNullOrEmpty(evaluationPath)) return;
            string fullPath = Path.GetFullPath(evaluationPath);
            if (!Directory.Exists(fullPath)) return;

            string[] extensions = { "*.wav", "*.mp3", "*.ogg", "*.flac" };
            variationPaths = extensions.SelectMany(ext => Directory.GetFiles(fullPath, ext))
                .OrderBy(f => f)
                .Select(f => "Assets" + f.Substring(Application.dataPath.Length).Replace("\\", "/"))
                .ToList();

            if (variationPaths.Count > 0) currentIndex = 0;
            else currentIndex = -1;
        }

        private void PlayCurrent()
        {
            if (currentIndex < 0 || currentIndex >= variationPaths.Count) return;

            StopPlayback();
            AudioClip clip = AssetDatabase.LoadAssetAtPath<AudioClip>(variationPaths[currentIndex]);
            if (clip != null)
            {
                EditorAudioUtil.PlayClip(clip);
                lastPlayTime = EditorApplication.timeSinceStartup;
            }
        }

        private void StopPlayback()
        {
            EditorAudioUtil.StopAllClips();
        }

        private void NextVariation()
        {
            if (variationPaths.Count == 0) return;
            currentIndex = (currentIndex + 1) % variationPaths.Count;
            PlayCurrent();
        }

        private void PrevVariation()
        {
            if (variationPaths.Count == 0) return;
            currentIndex = (currentIndex - 1 + variationPaths.Count) % variationPaths.Count;
            PlayCurrent();
        }

        private void DeleteCurrent()
        {
            if (currentIndex < 0 || currentIndex >= variationPaths.Count) return;
            DeleteVariationAt(currentIndex);
        }

        private void DeleteVariationAt(int index)
        {
            if (index < 0 || index >= variationPaths.Count) return;

            string path = variationPaths[index];
            if (EditorUtility.DisplayDialog("Delete Variation", $"Are you sure you want to delete {Path.GetFileName(path)}?", "Delete", "Cancel"))
            {
                AssetDatabase.DeleteAsset(path);
                variationPaths.RemoveAt(index);
                if (currentIndex >= variationPaths.Count) currentIndex = variationPaths.Count - 1;
                if (currentIndex >= 0) PlayCurrent();
            }
        }

        private void Generate()
        {
            List<string> paths = new List<string>();
            if (currentMode == Mode.LocalFiles)
            {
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
                    EditorUtility.DisplayDialog("Error", "Please add at least one source audio file.", "OK");
                    return;
                }
            }
            else
            {
                if (string.IsNullOrEmpty(remotePrompt))
                {
                    EditorUtility.DisplayDialog("Error", "Please enter a prompt for remote generation.", "OK");
                    return;
                }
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
                currentMode == Mode.RemoteText ? remotePrompt : null,
                remoteDuration,
                remoteInfluence,
                (success, msg) =>
                {
                    if (success)
                    {
                        AssetDatabase.Refresh();
                        evaluationPath = "Assets/" + outputSubDir + "/" + packName;
                        LoadVariations();
                        showEvaluation = true;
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
