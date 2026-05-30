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
            Action<bool, string> onComplete)
        {
            string pythonExe = GetPythonExecutable();

            // Assume the CLI script is located relative to the Unity project root or package
            string scriptPath = Path.GetFullPath("audio-variation-generator/audio_variation_baker/cli.py");

            if (!File.Exists(scriptPath))
            {
                Debug.LogError($"Python script not found at {scriptPath}");
                onComplete?.Invoke(false, "CLI script missing.");
                return;
            }

            List<string> args = new List<string>();
            args.Add(scriptPath);
            foreach (var path in inputPaths) args.Add($"\"{path}\"");
            args.Add("--pack-name"); args.Add($"\"{packName}\"");
            args.Add("--category"); args.Add(category);
            args.Add("--num"); args.Add(numOutputs.ToString());
            args.Add("--amount"); args.Add(amount.ToString("F2"));
            args.Add("--seed"); args.Add(seed.ToString());
            args.Add("--out"); args.Add($"\"{outputDir}\"");

            string fullArgs = string.Join(" ", args);
            Debug.Log($"Executing: {pythonExe} {fullArgs}");

            ProcessStartInfo psi = new ProcessStartInfo
            {
                FileName = pythonExe,
                Arguments = fullArgs,
                RedirectStandardOutput = true,
                RedirectStandardError = true,
                UseShellExecute = false,
                CreateNoWindow = true,
                EnvironmentVariables = { ["PYTHONPATH"] = Path.GetFullPath("audio-variation-generator") }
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
