// What the Mac can ask for, and how to read the details of each command.

export function normalizeUrl(rawValue) {
  return String(rawValue || "").trim().replace(/\/+$/, "");
}

export function isPlayToneCommand(command) {
  return command && command.kind === "play_tone";
}

export function isMicMeterCommand(command) {
  return command && command.kind === "enable_mic_meter";
}

export function isMediaVolumeCommand(command) {
  return command && command.kind === "set_media_volume_steps_from_min";
}

export function micMeterToneFrequencyHz(command) {
  if (!command || typeof command !== "object") {
    return null;
  }
  const direct = positiveNumber(command.target_tone_frequency_hz);
  if (direct !== null) {
    return direct;
  }
  return isPlayToneCommand(command) ? positiveNumber(command.frequency_hz) : null;
}

export function micMeterToneBankHz(command) {
  const list = command?.target_tone_frequencies_hz;
  if (!Array.isArray(list)) {
    return [];
  }
  return list.map(Number).filter((value) => Number.isFinite(value) && value > 0).slice(0, 8);
}

export function mediaVolumeStepsFromMin(command) {
  if (!isMediaVolumeCommand(command)) {
    return null;
  }
  const direct = Number(command.steps_from_min);
  return Number.isFinite(direct) ? direct : null;
}

// Everything the mic meter needs to know from the current command.
export function micMeterSettings(command) {
  const listening = isMicMeterCommand(command);
  const rawCaptureConfig = listening ? normalizeRawCaptureConfig(command.raw_capture) : null;
  const micConfig = listening ? command.mic_config : null;
  return {
    targetToneFrequencyHz: micMeterToneFrequencyHz(command),
    toneBankHz: micMeterToneBankHz(command),
    rawCaptureConfig,
    rawCaptureConfigKey: rawCaptureKey(command, rawCaptureConfig, micConfig?.audio_source || "default"),
    micConfig,
  };
}

// Changes whenever a new recording should be armed.
function rawCaptureKey(command, config, audioSource) {
  if (!config) {
    return `disabled:${audioSource}`;
  }
  const commandId = String(command?.command_id || config.capture_id);
  return `${commandId}:${config.capture_id}:${config.label}:${config.target_sample_count}:${audioSource}`;
}

function normalizeRawCaptureConfig(rawCaptureConfig) {
  if (!rawCaptureConfig || typeof rawCaptureConfig !== "object" || !rawCaptureConfig.enabled) {
    return null;
  }
  const targetDurationSec = positiveNumber(rawCaptureConfig.target_duration_sec || 0);
  if (targetDurationSec === null) {
    return null;
  }
  const sampleRate = positiveNumber(rawCaptureConfig.sample_rate || 48000) ?? 48000;
  return {
    capture_id: String(rawCaptureConfig.capture_id || "").trim() || `capture-${Date.now()}`,
    label: String(rawCaptureConfig.label || "raw_capture").trim() || "raw_capture",
    sample_rate: sampleRate,
    target_duration_sec: targetDurationSec,
    target_sample_count: Math.max(1, Math.round(targetDurationSec * sampleRate)),
  };
}

function positiveNumber(value) {
  const number = Number(value);
  return Number.isFinite(number) && number > 0 ? number : null;
}
