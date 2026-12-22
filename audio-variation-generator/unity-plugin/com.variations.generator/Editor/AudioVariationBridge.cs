using System;
using System.Collections.Generic;
using System.Diagnostics;
using System.Globalization;
using System.IO;
using UnityEditor;
using UnityEngine;
using Debug = UnityEngine.Debug;

namespace AudioVariation.Editor
{
    /// <summary>Runs the optional local Python baker without blocking the Unity editor.</summary>
    public static class AudioVariationBridge
    {
        private const string PythonPathKey = "AudioVariation.PythonPath";
        private const string CliPathKey = "AudioVariation.CliPath";

        public static string PythonExecutable
        {
            get => EditorPrefs.GetString(PythonPathKey, string.Empty);
            set => EditorPrefs.SetString(PythonPathKey, value ?? string.Empty);
        }

        public static string PythonScriptPath
        {
            get => EditorPrefs.GetString(CliPathKey, FindBundledCliPath());
            set => EditorPrefs.SetString(CliPathKey, value ?? string.Empty);
        }

        public static bool IsConfigured => File.Exists(PythonScriptPath);

        /// <summary>Starts a generation job and invokes the callback on Unity's main thread.</summary>
        public static void GeneratePack(
            IReadOnlyList<string> inputPaths,
            string packName,
            string category,
            int numOutputs,
            float amount,
            int seed,
            string outputDir,
            string remotePrompt,
            float remoteDuration,
            float remoteInfluence,
            bool remoteLoop,
            string remoteModelId,
            string remoteOutputFormat,
            string apiKey,
            Action<bool, string> onComplete)
        {
            string scriptPath = PythonScriptPath;
            if (!File.Exists(scriptPath))
            {
                onComplete?.Invoke(false, "Choose the audio_variation_baker/cli.py file in Generator Settings first.");
                return;
            }

            string python = string.IsNullOrWhiteSpace(PythonExecutable) ? FindPythonExecutable() : PythonExecutable;
            List<string> arguments = new List<string> { scriptPath };
            if (inputPaths != null)
            {
                foreach (string inputPath in inputPaths)
                {
                    if (!string.IsNullOrWhiteSpace(inputPath)) arguments.Add(inputPath);
                }
            }

            arguments.Add("--pack-name"); arguments.Add(packName);
            arguments.Add("--category"); arguments.Add(category);
            arguments.Add("--num"); arguments.Add(numOutputs.ToString(CultureInfo.InvariantCulture));
            arguments.Add("--amount"); arguments.Add(amount.ToString("0.###", CultureInfo.InvariantCulture));
            arguments.Add("--seed"); arguments.Add(seed.ToString(CultureInfo.InvariantCulture));
            arguments.Add("--out"); arguments.Add(outputDir);

            if (!string.IsNullOrWhiteSpace(remotePrompt))
            {
                arguments.Add("--remote-prompt"); arguments.Add(remotePrompt);
                if (remoteDuration > 0f) { arguments.Add("--remote-duration"); arguments.Add(remoteDuration.ToString("0.###", CultureInfo.InvariantCulture)); }
                arguments.Add("--remote-influence"); arguments.Add(remoteInfluence.ToString("0.###", CultureInfo.InvariantCulture));
                if (remoteLoop) arguments.Add("--remote-loop");
                if (!string.IsNullOrWhiteSpace(remoteModelId)) { arguments.Add("--remote-model-id"); arguments.Add(remoteModelId); }
                if (!string.IsNullOrWhiteSpace(remoteOutputFormat)) { arguments.Add("--remote-output-format"); arguments.Add(remoteOutputFormat); }
            }

            ProcessStartInfo startInfo = new ProcessStartInfo
            {
                FileName = python,
                Arguments = JoinArguments(arguments),
                WorkingDirectory = Path.GetDirectoryName(scriptPath),
                RedirectStandardOutput = true,
                RedirectStandardError = true,
                UseShellExecute = false,
                CreateNoWindow = true
            };

            if (!string.IsNullOrWhiteSpace(apiKey))
            {
                startInfo.EnvironmentVariables["ELEVENLABS_API_KEY"] = apiKey;
            }

            Process process = new Process { StartInfo = startInfo, EnableRaisingEvents = true };
            process.Exited += (_, __) =>
            {
                string output = process.StandardOutput.ReadToEnd();
                string error = process.StandardError.ReadToEnd();
                bool success = process.ExitCode == 0;
                string message = string.IsNullOrWhiteSpace(error) ? output : error;
                EditorApplication.delayCall += () =>
                {
                    process.Dispose();
                    onComplete?.Invoke(success, string.IsNullOrWhiteSpace(message) ? "The generator returned no details." : message.Trim());
                };
            };

            try
            {
                process.Start();
            }
            catch (Exception exception)
            {
                process.Dispose();
                onComplete?.Invoke(false, $"Could not start Python: {exception.Message}");
            }
        }

        public static string FindPythonExecutable()
        {
            foreach (string candidate in new[] { "python3", "python" })
            {
                try
                {
                    using (Process process = Process.Start(new ProcessStartInfo
                    {
                        FileName = candidate,
                        Arguments = "--version",
                        RedirectStandardOutput = true,
                        RedirectStandardError = true,
                        UseShellExecute = false,
                        CreateNoWindow = true
                    }))
                    {
                        process.WaitForExit();
                        if (process.ExitCode == 0) return candidate;
                    }
                }
                catch (Exception) { }
            }

            return "python3";
        }

        private static string FindBundledCliPath()
        {
            string projectRoot = Path.GetFullPath(Path.Combine(Application.dataPath, ".."));
            string[] candidates =
            {
                Path.Combine(projectRoot, "audio_variation_baker", "cli.py"),
                Path.Combine(projectRoot, "audio-variation-generator", "audio_variation_baker", "cli.py")
            };

            foreach (string candidate in candidates)
            {
                if (File.Exists(candidate)) return candidate;
            }

            return string.Empty;
        }

        private static string JoinArguments(IReadOnlyList<string> arguments)
        {
            List<string> quoted = new List<string>(arguments.Count);
            foreach (string argument in arguments) quoted.Add(QuoteArgument(argument));
            return string.Join(" ", quoted);
        }

        private static string QuoteArgument(string argument)
        {
            string value = argument ?? string.Empty;
            return "\"" + value.Replace("\\", "\\\\").Replace("\"", "\\\"") + "\"";
        }
    }
}
