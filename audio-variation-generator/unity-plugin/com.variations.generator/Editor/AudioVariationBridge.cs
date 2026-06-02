using System;
using System.Diagnostics;
using System.IO;
using System.Collections.Generic;
using UnityEditor;
using UnityEngine;
using Debug = UnityEngine.Debug;

namespace AudioVariation.Editor
{
    public static class AudioVariationBridge
    {
        private const string PrefsKey = "AudioVariation_PythonScriptPath";

        public static string PythonScriptPath
        {
            get => EditorPrefs.GetString(PrefsKey, Path.GetFullPath("audio-variation-generator/audio_variation_baker/cli.py"));
            set => EditorPrefs.SetString(PrefsKey, value);
        }

        public static string GetPythonExecutable()
        {
            // Simple heuristic to find python
            string[] possibleNames = { "python3", "python" };
            foreach (var name in possibleNames)
            {
                try
                {
                    ProcessStartInfo psi = new ProcessStartInfo
                    {
                        FileName = name,
                        Arguments = "--version",
                        RedirectStandardOutput = true,
                        UseShellExecute = false,
                        CreateNoWindow = true
                    };
                    using (Process p = Process.Start(psi))
                    {
                        p.WaitForExit();
                        if (p.ExitCode == 0) return name;
                    }
                }
                catch { }
            }
            return "python3"; // Default fallback
        }

        public static void GeneratePack(
            string[] inputPaths,
            string packName,
            string category,
            int numOutputs,
            float amount,
            int seed,
            string outputDir,
            string remotePrompt,
            float remoteDuration,
            float remoteInfluence,
            Action<bool, string> onComplete)
        {
            string pythonExe = GetPythonExecutable();
            string scriptPath = PythonScriptPath;

            if (!File.Exists(scriptPath))
            {
                Debug.LogError($"Python script not found at {scriptPath}. Please set the correct path in the Variation Generator window.");
                onComplete?.Invoke(false, $"CLI script missing at {scriptPath}");
                return;
            }

            List<string> args = new List<string>();
            args.Add(scriptPath);

            if (inputPaths != null && inputPaths.Length > 0)
            {
                foreach (var path in inputPaths) args.Add($"\"{path}\"");
            }

            args.Add("--pack-name"); args.Add($"\"{packName}\"");
            args.Add("--category"); args.Add(category);
            args.Add("--num"); args.Add(numOutputs.ToString());
            args.Add("--amount"); args.Add(amount.ToString("F2"));
            args.Add("--seed"); args.Add(seed.ToString());
            args.Add("--out"); args.Add($"\"{outputDir}\"");

            if (!string.IsNullOrEmpty(remotePrompt))
            {
                args.Add("--remote-prompt"); args.Add($"\"{remotePrompt}\"");
                if (remoteDuration > 0)
                {
                    args.Add("--remote-duration"); args.Add(remoteDuration.ToString("F1"));
                }
                args.Add("--remote-influence"); args.Add(remoteInfluence.ToString("F2"));
            }

            string fullArgs = string.Join(" ", args);

            // Assume engine is in the same directory as the script
            string engineDir = Path.GetDirectoryName(Path.GetDirectoryName(scriptPath));

            ProcessStartInfo psi = new ProcessStartInfo
            {
                FileName = pythonExe,
                Arguments = fullArgs,
                RedirectStandardOutput = true,
                RedirectStandardError = true,
                UseShellExecute = false,
                CreateNoWindow = true,
                EnvironmentVariables = { ["PYTHONPATH"] = engineDir }
            };

            Process process = new Process { StartInfo = psi };
            process.EnableRaisingEvents = true;

            string output = "";
            string error = "";

            process.OutputDataReceived += (s, e) => { if (e.Data != null) output += e.Data + "\n"; };
            process.ErrorDataReceived += (s, e) => { if (e.Data != null) error += e.Data + "\n"; };

            process.Exited += (s, e) =>
            {
                bool success = process.ExitCode == 0;
                UnityEditor.EditorApplication.delayCall += () =>
                {
                    if (success)
                    {
                        Debug.Log($"Variation generation successful!\n{output}");
                        onComplete?.Invoke(true, output);
                    }
                    else
                    {
                        Debug.LogError($"Variation generation failed!\n{error}");
                        onComplete?.Invoke(false, error);
                    }
                };
                process.Dispose();
            };

            process.Start();
            process.BeginOutputReadLine();
            process.BeginErrorReadLine();
        }
    }
}
