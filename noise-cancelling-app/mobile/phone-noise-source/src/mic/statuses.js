// The mic meter's status objects. The Mac reads these from the heartbeat.

import { captureStatus } from "./rawCapture";

const SILENT = { ok: false, rms_dbfs: -120, peak_dbfs: -120, sample_rate: 48000 };
const NO_EFFECTS = { agc_enabled: false, ns_enabled: false, aec_enabled: false };

export function notStartedStatus() {
  return { ...SILENT, updated_at_ms: null, detail: "Mic meter disabled while we stabilize the phone app.",
    raw_audio_capture: null };
}

export function startingStatus() {
  return { ...SILENT, updated_at_ms: null, detail: "Starting mic meter...", raw_audio_capture: null };
}

export function disabledByMacStatus() {
  return {
    ...SILENT,
    updated_at_ms: Date.now(),
    detail: "Mic meter disabled from the Mac control path.",
    is_streaming: false,
    active_mic_config: null,
    audio_effects: null,
    low_frequency_estimate: null,
    low_frequency_telemetry: null,
    target_tone_estimate: null,
    target_tone_telemetry: null,
    raw_audio_capture: null,
  };
}

export function failedStatus(detail, rawCapture) {
  return { ...SILENT, updated_at_ms: Date.now(), detail, is_streaming: false, raw_audio_capture: rawCapture };
}

export function warmingUpStatus(audioSource, rawCapture) {
  return {
    ...SILENT,
    ok: true,
    updated_at_ms: Date.now(),
    detail: "Mic meter warming up...",
    is_streaming: true,
    active_mic_config: { audio_source: audioSource },
    audio_effects: { ...NO_EFFECTS },
    raw_audio_capture: rawCapture,
  };
}

// The native stream reports that it started, stopped or stalled.
export function streamStatus(previous, status) {
  const number = (value) => (Number.isFinite(Number(value)) ? Number(value) : null);
  return {
    ...previous,
    ok: Boolean(status?.isStreaming),
    is_streaming: Boolean(status?.isStreaming),
    updated_at_ms: number(status?.updatedAtMs) ?? Date.now(),
    detail: status?.detail || "Mic meter active",
    stream_heartbeat: {
      active_source_value: number(status?.activeSourceValue),
      buffer_count: number(status?.bufferCount),
      last_buffer_at_ms: number(status?.lastBufferAtMs),
      last_buffer_age_ms: number(status?.lastBufferAgeMs),
      last_read_bytes: number(status?.lastReadBytes),
    },
  };
}

export function liveStatus(session, { levels, sampleRate, micConfig, lowFrequency, targetTone, toneBank }) {
  const summary = ["magnitude_dbfs", "confidence_db", "phase_deg"];
  return {
    ok: true,
    rms_dbfs: levels.rms_dbfs,
    peak_dbfs: levels.peak_dbfs,
    sample_rate: sampleRate,
    updated_at_ms: Date.now(),
    detail: "Mic meter active",
    is_streaming: true,
    active_mic_config: micConfig || { audio_source: "default" },
    audio_effects: { ...NO_EFFECTS },
    low_frequency_estimate: pick(lowFrequency, ["frequency_hz", ...summary]),
    low_frequency_telemetry: lowFrequency,
    target_tone_estimate: pick(targetTone, ["frequency_hz", "target_frequency_hz", ...summary]),
    target_tone_telemetry: targetTone,
    tone_bank_telemetry: toneBank,
    raw_audio_capture: captureStatus(session),
  };
}

export function isMicMeterFresh(status, maxAgeMs = 5000) {
  const lastBufferAgeMs = Number(status?.stream_heartbeat?.last_buffer_age_ms);
  if (Number.isFinite(lastBufferAgeMs) && lastBufferAgeMs >= 0) {
    return lastBufferAgeMs <= maxAgeMs;
  }
  const updatedAtMs = Math.max(
    Number(status?.updated_at_ms) || 0,
    Number(status?.stream_heartbeat?.last_buffer_at_ms) || 0,
    Number(status?.low_frequency_telemetry?.updated_at_ms) || 0,
    Number(status?.target_tone_telemetry?.updated_at_ms) || 0,
  );
  if (!Number.isFinite(updatedAtMs) || updatedAtMs <= 0) {
    return false;
  }
  return Date.now() - updatedAtMs <= maxAgeMs;
}

function pick(source, keys) {
  return source ? Object.fromEntries(keys.map((key) => [key, source[key]])) : null;
}
