using System.Collections.Generic;
using System.IO;
using AudioVariation.Runtime;
using UnityEditor;
using UnityEngine;

namespace AudioVariation.Editor
{
    public sealed class AudioVariationSetupWindow : EditorWindow
    {
        private string importFolder = "Assets/GeneratedVariations";
        private Vector2 scrollPosition;
        private string lastStatus = "Ready to import a generated pack.";
        private VariationPack selectedPack;
        private AudioSource previewSource;
        private VariationPackPlayer previewPlayer;

        [MenuItem("Window/Audio Variation/Setup")]
        public static void ShowWindow()
        {
            GetWindow<AudioVariationSetupWindow>("Audio Variation Setup");
        }

        private void OnGUI()
        {
            scrollPosition = EditorGUILayout.BeginScrollView(scrollPosition);

            DrawHeader();
            GUILayout.Space(8);
            DrawInstallSection();
            GUILayout.Space(8);
            DrawImportSection();
            GUILayout.Space(8);
            DrawPreviewSection();
            GUILayout.Space(8);
            DrawStatusSection();

            EditorGUILayout.EndScrollView();
        }

        private void DrawHeader()
        {
            GUILayout.BeginVertical(EditorStyles.helpBox);
            GUILayout.Label("Audio Variation Generator", EditorStyles.boldLabel);
            EditorGUILayout.LabelField("Native Unity package for importing baked variation packs and previewing them in-editor.", EditorStyles.wordWrappedLabel);
            GUILayout.EndVertical();
        }

        private void DrawInstallSection()
        {
            GUILayout.BeginVertical(EditorStyles.helpBox);
            GUILayout.Label("1. Install", EditorStyles.boldLabel);
            EditorGUILayout.LabelField("Install this folder as a local package through Unity Package Manager.", EditorStyles.wordWrappedLabel);
            EditorGUILayout.HelpBox("The package is self-contained. Runtime playback uses only Unity clips and the generated JSON metadata.", MessageType.Info);

            GUILayout.BeginHorizontal();
            if (GUILayout.Button("Generate Sounds"))
            {
                VariationGeneratorWindow.ShowWindow();
            }

            if (GUILayout.Button("Open Preview Browser"))
            {
                VariationPackPreviewWindow.ShowWindow();
            }

            if (GUILayout.Button("Open Package Folder"))
            {
                string packageRoot = GetPackageRootPath();
                if (!string.IsNullOrEmpty(packageRoot))
                {
                    EditorUtility.RevealInFinder(packageRoot);
                }
            }
            GUILayout.EndHorizontal();
            GUILayout.EndVertical();
        }

        private void DrawImportSection()
        {
            GUILayout.BeginVertical(EditorStyles.helpBox);
            GUILayout.Label("2. Import Pack", EditorStyles.boldLabel);
            EditorGUILayout.LabelField("For no-code generation, use Generate Sounds above. This import step is for packs created outside Unity.", EditorStyles.wordWrappedLabel);

            EditorGUILayout.BeginHorizontal();
            importFolder = EditorGUILayout.TextField("Generated Folder", importFolder);
            if (GUILayout.Button("...", GUILayout.Width(30)))
            {
                string chosen = EditorUtility.OpenFolderPanel("Select generated variation folder", Application.dataPath, "");
                string assetPath = VariationPackPathUtility.ToAssetPath(chosen);
                if (!string.IsNullOrEmpty(assetPath))
                {
                    importFolder = assetPath;
                }
                else
                {
                    EditorUtility.DisplayDialog("Outside Project", "Choose a folder inside this Unity project's Assets directory.", "OK");
                }
            }
            EditorGUILayout.EndHorizontal();

            GUILayout.BeginHorizontal();
            if (GUILayout.Button("Import Folder"))
            {
                VariationPackImportResult result = VariationPackImporter.ImportFromFolder(importFolder);
                lastStatus = result.message;
                if (result.success)
                {
                    selectedPack = result.pack;
                    EditorGUIUtility.PingObject(result.pack);
                }
            }

            if (GUILayout.Button("Create Preview Player"))
            {
                CreatePreviewPlayer();
            }
            GUILayout.EndHorizontal();
            GUILayout.EndVertical();
        }

        private void DrawPreviewSection()
        {
            GUILayout.BeginVertical(EditorStyles.helpBox);
            GUILayout.Label("3. Preview", EditorStyles.boldLabel);

            selectedPack = (VariationPack)EditorGUILayout.ObjectField("Variation Pack", selectedPack, typeof(VariationPack), false);
            previewSource = (AudioSource)EditorGUILayout.ObjectField("Audio Source", previewSource, typeof(AudioSource), true);

            if (previewSource != null)
            {
                previewPlayer = previewSource.GetComponent<VariationPackPlayer>();
                if (previewPlayer == null && GUILayout.Button("Add Player Component"))
                {
                    previewPlayer = Undo.AddComponent<VariationPackPlayer>(previewSource.gameObject);
                    previewSource = previewSource.GetComponent<AudioSource>();
                }
            }

            if (previewPlayer != null)
            {
                previewPlayer.Pack = selectedPack;
            }

            GUILayout.BeginHorizontal();
            GUI.enabled = selectedPack != null && previewSource != null;
            if (GUILayout.Button("Play Random"))
            {
                EnsurePreviewPlayer();
                previewPlayer.Pack = selectedPack;
                previewPlayer.PlayRandom();
            }

            if (GUILayout.Button("Stop"))
            {
                previewPlayer?.Stop();
            }
            GUI.enabled = true;
            GUILayout.EndHorizontal();

            GUILayout.EndVertical();
        }

        private void DrawStatusSection()
        {
            GUILayout.BeginVertical(EditorStyles.helpBox);
            GUILayout.Label("Status", EditorStyles.boldLabel);
            EditorGUILayout.TextArea(lastStatus, GUILayout.MinHeight(40));
            GUILayout.EndVertical();
        }

        private void CreatePreviewPlayer()
        {
            GameObject previewObject = new GameObject("Variation Pack Preview");
            Undo.RegisterCreatedObjectUndo(previewObject, "Create Variation Pack Preview");
            previewSource = Undo.AddComponent<AudioSource>(previewObject);
            previewPlayer = Undo.AddComponent<VariationPackPlayer>(previewObject);
            previewPlayer.Pack = selectedPack;
            Selection.activeGameObject = previewObject;
            lastStatus = "Created a preview player GameObject.";
        }

        private void EnsurePreviewPlayer()
        {
            if (previewPlayer != null)
            {
                return;
            }

            if (previewSource == null)
            {
                CreatePreviewPlayer();
                return;
            }

            previewPlayer = previewSource.GetComponent<VariationPackPlayer>();
            if (previewPlayer == null)
            {
                previewPlayer = Undo.AddComponent<VariationPackPlayer>(previewSource.gameObject);
            }
        }

        private static string GetPackageRootPath()
        {
            string[] scriptGuids = AssetDatabase.FindAssets("AudioVariationSetupWindow t:MonoScript");
            if (scriptGuids.Length == 0)
            {
                return string.Empty;
            }

            string scriptPath = AssetDatabase.GUIDToAssetPath(scriptGuids[0]);
            if (string.IsNullOrEmpty(scriptPath))
            {
                return string.Empty;
            }

            string packageAssetPath = Path.GetDirectoryName(Path.GetDirectoryName(scriptPath));
            if (string.IsNullOrEmpty(packageAssetPath))
            {
                return string.Empty;
            }

            string projectRoot = Path.GetFullPath(Path.Combine(Application.dataPath, ".."));
            return Path.GetFullPath(Path.Combine(projectRoot, packageAssetPath));
        }
    }
}
