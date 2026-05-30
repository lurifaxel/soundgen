using System;
using System.Reflection;
using UnityEditor;
using UnityEngine;

namespace AudioVariation.Editor
{
    public static class EditorAudioUtil
    {
        public static void PlayClip(AudioClip clip)
        {
            if (clip == null) return;

            Assembly unityEditorAssembly = typeof(AudioImporter).Assembly;
            Type audioUtilClass = unityEditorAssembly.GetType("UnityEditor.AudioUtil");
            MethodInfo method = audioUtilClass.GetMethod(
                "PlayClip",
                BindingFlags.Static | BindingFlags.Public,
                null,
                new[] { typeof(AudioClip) },
                null
            );
            method.Invoke(null, new object[] { clip });
        }

        public static void StopAllClips()
        {
            Assembly unityEditorAssembly = typeof(AudioImporter).Assembly;
            Type audioUtilClass = unityEditorAssembly.GetType("UnityEditor.AudioUtil");
            MethodInfo method = audioUtilClass.GetMethod(
                "StopAllClips",
                BindingFlags.Static | BindingFlags.Public
            );
            method.Invoke(null, null);
        }

        public static bool IsClipPlaying()
        {
            Assembly unityEditorAssembly = typeof(AudioImporter).Assembly;
            Type audioUtilClass = unityEditorAssembly.GetType("UnityEditor.AudioUtil");
            MethodInfo method = audioUtilClass.GetMethod(
                "IsAnyClipPlaying",
                BindingFlags.Static | BindingFlags.Public
            );
            return (bool)method.Invoke(null, null);
        }
    }
}
