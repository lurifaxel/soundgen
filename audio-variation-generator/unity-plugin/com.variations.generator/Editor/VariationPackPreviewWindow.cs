using System.Collections.Generic;
using System.Linq;
using AudioVariation.Runtime;
using UnityEditor;
using UnityEngine;

namespace AudioVariation.Editor
{
    public sealed class VariationPackPreviewWindow : EditorWindow
    {
        private readonly List<VariationPack> packs = new List<VariationPack>();
        private Vector2 packListScroll;
        private Vector2 clipListScroll;
        private VariationPack selectedPack;
        private VariationPlaybackState playbackState = new VariationPlaybackState();
        private System.Random random = new System.Random(42);
        private AudioSource previewSource;
        private VariationSelection currentSelection;
        private string status = "Select a variation pack to begin.";

        [MenuItem("Window/Audio Variation/Preview")]
        public static void ShowWindow()
        {
            GetWindow<VariationPackPreviewWindow>("Variation Preview");
        }

        private void OnEnable()
        {
            RefreshPackList();
        }

        private void OnGUI()
        {
            EditorGUILayout.BeginHorizontal();
            DrawPackList();
            DrawDetails();
            EditorGUILayout.EndHorizontal();
        }

        private void DrawPackList()
        {
            GUILayout.BeginVertical(GUILayout.Width(260));
            GUILayout.Label("Imported Packs", EditorStyles.boldLabel);

            if (GUILayout.Button("Refresh"))
            {
                RefreshPackList();
            }

            packListScroll = EditorGUILayout.BeginScrollView(packListScroll);
            foreach (VariationPack pack in packs)
            {
                bool isSelected = pack == selectedPack;
                GUIStyle style = isSelected ? EditorStyles.helpBox : EditorStyles.label;
                if (GUILayout.Button(string.IsNullOrEmpty(pack.PackName) ? pack.name : pack.PackName, style))
                {
                    SelectPack(pack);
                }
            }
            EditorGUILayout.EndScrollView();

            GUILayout.EndVertical();
        }

        private void DrawDetails()
        {
            GUILayout.BeginVertical(EditorStyles.helpBox);
            GUILayout.Label("Playback", EditorStyles.boldLabel);

            VariationPack chosenPack = (VariationPack)EditorGUILayout.ObjectField("Variation Pack", selectedPack, typeof(VariationPack), false);
            previewSource = (AudioSource)EditorGUILayout.ObjectField("Preview Source", previewSource, typeof(AudioSource), true);

            if (chosenPack != selectedPack)
            {
                SelectPack(chosenPack);
            }

            if (selectedPack != null)
            {
                EditorGUILayout.LabelField("Pack Name", selectedPack.PackName);
                EditorGUILayout.LabelField("Category", selectedPack.Category);
                EditorGUILayout.LabelField("Variations", selectedPack.Count.ToString());
            }

            GUILayout.BeginHorizontal();
            GUI.enabled = selectedPack != null && previewSource != null;
            if (GUILayout.Button("Previous"))
            {
                PlayRelative(-1);
            }

            if (GUILayout.Button("Play"))
            {
                PlayCurrent();
            }

            if (GUILayout.Button("Next"))
            {
                PlayRelative(1);
            }

            if (GUILayout.Button("Stop"))
            {
                EditorAudioUtil.StopAllClips();
            }
            GUI.enabled = true;
            GUILayout.EndHorizontal();

            if (selectedPack != null)
            {
                GUILayout.Space(6);
                GUILayout.Label("Clips", EditorStyles.boldLabel);
                clipListScroll = EditorGUILayout.BeginScrollView(clipListScroll, GUILayout.MinHeight(220));
                for (int i = 0; i < selectedPack.Files.Count; i++)
                {
                    VariationPackFileEntry entry = selectedPack.Files[i];
                    if (entry == null || entry.clip == null)
                    {
                        continue;
                    }

                    GUILayout.BeginHorizontal();
                    GUILayout.Label($"{i + 1:000}", GUILayout.Width(36));
                    if (GUILayout.Button(entry.clip.name, EditorStyles.label))
                    {
                        currentSelection = selectedPack.SelectVariationAt(i, random);
                        PlayCurrent();
                    }
                    GUILayout.Label($"{entry.duration_ms} ms", GUILayout.Width(88));
                    GUILayout.EndHorizontal();
                }
                EditorGUILayout.EndScrollView();
            }

            GUILayout.Space(6);
            GUILayout.Label("Status", EditorStyles.boldLabel);
            EditorGUILayout.TextArea(status, GUILayout.MinHeight(48));
            GUILayout.EndVertical();
        }

        private void RefreshPackList()
        {
            packs.Clear();
            string[] guids = AssetDatabase.FindAssets("t:VariationPack");
            foreach (string guid in guids)
            {
                string path = AssetDatabase.GUIDToAssetPath(guid);
                VariationPack pack = AssetDatabase.LoadAssetAtPath<VariationPack>(path);
                if (pack != null)
                {
                    packs.Add(pack);
                }
            }

            packs.Sort((left, right) => string.Compare(left.PackName, right.PackName));
        }

        private void SelectPack(VariationPack pack)
        {
            selectedPack = pack;
            playbackState.Reset();
            currentSelection = default;
            status = pack != null ? $"Loaded {pack.PackName}." : "Select a variation pack to begin.";
        }

        private void PlayCurrent()
        {
            if (selectedPack == null || previewSource == null)
            {
                status = "Assign a pack and an AudioSource first.";
                return;
            }

            if (!currentSelection.IsValid)
            {
                currentSelection = selectedPack.SelectVariation(playbackState, random);
            }

            if (!currentSelection.IsValid)
            {
                status = "The selected pack has no playable clips.";
                return;
            }

            VariationPack.PlayOn(previewSource, currentSelection);
            status = $"Playing {currentSelection.Clip.name} at index {currentSelection.Index + 1}.";
        }

        private void PlayRelative(int offset)
        {
            if (selectedPack == null)
            {
                return;
            }

            if (selectedPack.Count == 0)
            {
                return;
            }

            int currentIndex = currentSelection.IsValid ? currentSelection.Index : 0;
            int nextIndex = (currentIndex + offset) % selectedPack.Count;
            if (nextIndex < 0)
            {
                nextIndex += selectedPack.Count;
            }

            currentSelection = selectedPack.SelectVariationAt(nextIndex, random);
            PlayCurrent();
        }
    }
}
