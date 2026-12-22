using System;
using System.Linq;
using System.Reflection;
using UnityEditor;
using UnityEngine;

namespace AudioVariation.Editor
{
    public static class EditorAudioUtil
    {
        private static readonly string[] PlayMethodNames = { "PlayPreviewClip", "PlayClip" };
        private static readonly string[] StopMethodNames = { "StopAllPreviewClips", "StopAllClips" };
        private static readonly string[] IsPlayingMethodNames = { "IsPreviewClipPlaying", "IsAnyClipPlaying" };

        public static bool PlayClip(AudioClip clip)
        {
            return InvokeAudioUtil(PlayMethodNames, clip);
        }

        public static bool StopAllClips()
        {
            return InvokeAudioUtil(StopMethodNames);
        }

        public static bool IsClipPlaying()
        {
            object result = InvokeAudioUtilReturn(IsPlayingMethodNames);
            return result is bool playing && playing;
        }

        private static bool InvokeAudioUtil(string[] methodNames, params object[] arguments)
        {
            return TryInvokeAudioUtil(methodNames, arguments);
        }

        private static object InvokeAudioUtilReturn(string[] methodNames, params object[] arguments)
        {
            Type audioUtilType = typeof(AudioImporter).Assembly.GetType("UnityEditor.AudioUtil");
            if (audioUtilType == null)
            {
                return null;
            }

            MethodInfo method = methodNames
                .Select(name => FindMethod(audioUtilType, name, arguments))
                .FirstOrDefault(found => found != null);

            if (method == null)
            {
                return null;
            }

            try
            {
                return method.Invoke(null, arguments);
            }
            catch
            {
                return null;
            }
        }

        private static bool TryInvokeAudioUtil(string[] methodNames, params object[] arguments)
        {
            Type audioUtilType = typeof(AudioImporter).Assembly.GetType("UnityEditor.AudioUtil");
            if (audioUtilType == null)
            {
                return false;
            }

            MethodInfo method = methodNames
                .Select(name => FindMethod(audioUtilType, name, arguments))
                .FirstOrDefault(found => found != null);

            if (method == null)
            {
                return false;
            }

            try
            {
                method.Invoke(null, arguments);
                return true;
            }
            catch
            {
                return false;
            }
        }

        private static MethodInfo FindMethod(Type audioUtilType, string methodName, object[] arguments)
        {
            Type[] parameterTypes = arguments.Select(GetParameterType).ToArray();

            MethodInfo method = audioUtilType.GetMethod(
                methodName,
                BindingFlags.Static | BindingFlags.Public | BindingFlags.NonPublic,
                null,
                parameterTypes,
                null
            );

            if (method != null)
            {
                return method;
            }

            return audioUtilType.GetMethods(BindingFlags.Static | BindingFlags.Public | BindingFlags.NonPublic)
                .FirstOrDefault(candidate =>
                {
                    if (candidate.Name != methodName)
                    {
                        return false;
                    }

                    ParameterInfo[] parameters = candidate.GetParameters();
                    if (parameters.Length != parameterTypes.Length)
                    {
                        return false;
                    }

                    for (int i = 0; i < parameters.Length; i++)
                    {
                        if (!parameters[i].ParameterType.IsAssignableFrom(parameterTypes[i]))
                        {
                            return false;
                        }
                    }

                    return true;
                });
        }

        private static Type GetParameterType(object argument)
        {
            return argument != null ? argument.GetType() : typeof(object);
        }
    }
}
