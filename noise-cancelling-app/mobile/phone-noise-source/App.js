import { useEffect, useRef, useState } from "react";
import {
  ActivityIndicator,
  Pressable,
  SafeAreaView,
  ScrollView,
  StatusBar,
  StyleSheet,
  Text,
  TextInput,
  View,
} from "react-native";
import { NativeModules } from "react-native";
import {
  requestRecordingPermissionsAsync,
  setAudioModeAsync,
  useAudioPlayer,
} from "expo-audio";
import {
  PCM_MIC_EXPECTED_NATIVE_MARKER,
  PCM_MIC_JS_MARKER,
  getPcmMicRuntimeInfo,
  usePcmMicStream,
} from "./src/pcm_mic_source";
import { decimate, referencePhaseDeg, toneBank } from "./src/tone_clock";

const DEFAULT_SERVER_URL = process.env.EXPO_PUBLIC_PHONE_LAB_SERVER_URL || "http://127.0.0.1:8765";
const APP_RUNTIME_MARKER = "phone-noise-source-pcm-lifecycle-2026-06-17_15-43";
const LOW_FREQ_MIN_HZ = 40;
const LOW_FREQ_MAX_HZ = 260;
const LOW_FREQ_STEP_HZ = 5;
const LOW_FREQ_WINDOW_SEC = 1.0;
const LOW_FREQ_UPDATE_MS = 500;
// Cancellation readings: short and sent as soon as computed, so the Mac reacts quickly.
const TONE_BANK_WINDOW_SEC = 0.4;
const TONE_BANK_UPDATE_MS = 80;
const LOW_FREQ_DECIMATION = 6;
const LOW_FREQ_BANDS = [
  { name: "40-80", low_hz: 40, high_hz: 80 },
  { name: "80-120", low_hz: 80, high_hz: 120 },
  { name: "120-180", low_hz: 120, high_hz: 180 },
  { name: "180-260", low_hz: 180, high_hz: 260 },
];
const TARGET_TONE_NEIGHBOR_OFFSETS_HZ = [-20, -15, -10, -5, 0, 5, 10, 15, 20];
const TONE_HISTORY_MAX = 6;

function normalizeUrl(rawValue) {
  return String(rawValue || "").trim().replace(/\/+$/, "");
}

function isPlayToneCommand(command) {
  return command && command.kind === "play_tone";
}

function isMicMeterCommand(command) {
  return command && command.kind === "enable_mic_meter";
}

function isMediaVolumeCommand(command) {
  return command && command.kind === "set_media_volume_steps_from_min";
}

function micMeterToneFrequencyHz(command) {
  if (!command || typeof command !== "object") {
    return null;
  }
  const direct = Number(command.target_tone_frequency_hz);
  if (Number.isFinite(direct) && direct > 0) {
    return direct;
  }
  if (isPlayToneCommand(command)) {
    const toneFrequency = Number(command.frequency_hz);
    return Number.isFinite(toneFrequency) && toneFrequency > 0 ? toneFrequency : null;
  }
  return null;
}

function micMeterToneBankHz(command) {
  const list = command?.target_tone_frequencies_hz;
  if (!Array.isArray(list)) {
    return [];
  }
  return list.map(Number).filter((value) => Number.isFinite(value) && value > 0).slice(0, 8);
}

function mediaVolumeStepsFromMin(command) {
  if (!isMediaVolumeCommand(command)) {
    return null;
  }
  const direct = Number(command.steps_from_min);
  return Number.isFinite(direct) ? direct : null;
}

function normalizeRawCaptureConfig(rawCaptureConfig) {
  if (!rawCaptureConfig || typeof rawCaptureConfig !== "object") {
    return null;
  }
  if (!rawCaptureConfig.enabled) {
    return null;
  }
  const targetDurationSec = Number(rawCaptureConfig.target_duration_sec || 0);
  const sampleRate = Number(rawCaptureConfig.sample_rate || 48000);
  if (!Number.isFinite(targetDurationSec) || targetDurationSec <= 0) {
    return null;
  }
  return {
    capture_id: String(rawCaptureConfig.capture_id || "").trim() || `capture-${Date.now()}`,
    label: String(rawCaptureConfig.label || "raw_capture").trim() || "raw_capture",
    sample_rate: Number.isFinite(sampleRate) && sampleRate > 0 ? sampleRate : 48000,
    target_duration_sec: targetDurationSec,
    target_sample_count: Math.max(1, Math.round(targetDurationSec * (Number.isFinite(sampleRate) && sampleRate > 0 ? sampleRate : 48000))),
  };
}

function normalizeMediaVolumeResult(result) {
  if (!result || typeof result !== "object") {
    return null;
  }
  return {
    ok: Boolean(result.ok),
    detail: String(result.detail || ""),
    stream: String(result.stream || "STREAM_MUSIC"),
    requested_steps_from_min: Number(result.requested_steps_from_min ?? 0),
    min_volume: Number(result.min_volume ?? 0),
    max_volume: Number(result.max_volume ?? 0),
    initial_volume: Number(result.initial_volume ?? 0),
    target_volume: Number(result.target_volume ?? 0),
    final_volume: Number(result.final_volume ?? 0),
    settle_ms: Number(result.settle_ms ?? 0),
    method: String(result.method || ""),
    method_detail: String(result.method_detail || ""),
    command_id: String(result.command_id || ""),
  };
}

function formatTimestamp(value) {
  if (!value) {
    return "<none>";
  }
  return new Intl.DateTimeFormat(undefined, {
    hour: "2-digit",
    minute: "2-digit",
    second: "2-digit",
  }).format(value);
}

function isMicMeterFresh(status, maxAgeMs = 5000) {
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

function rmsDbfsFromFloat32(buffer) {
  const frames = new Float32Array(buffer);
  if (!frames.length) {
    return { rms_dbfs: -120, peak_dbfs: -120 };
  }
  let sumSquares = 0;
  let peak = 0;
  for (const sample of frames) {
    const value = Number(sample);
    sumSquares += value * value;
    peak = Math.max(peak, Math.abs(value));
  }
  const rms = Math.sqrt(sumSquares / frames.length);
  return {
    rms_dbfs: 20 * Math.log10(Math.max(rms, 1e-6)),
    peak_dbfs: 20 * Math.log10(Math.max(peak, 1e-6)),
  };
}

function int16ToFloat32Samples(buffer) {
  const source = new Int16Array(buffer);
  const frames = new Float32Array(source.length);
  for (let index = 0; index < source.length; index += 1) {
    frames[index] = source[index] / 32768;
  }
  return frames;
}

function describeAudioBufferData(data) {
  if (!data) {
    return "<empty>";
  }
  if (data instanceof ArrayBuffer) {
    return `ArrayBuffer(${data.byteLength})`;
  }
  if (ArrayBuffer.isView(data)) {
    return `${data.constructor?.name || "TypedArray"}(${data.byteLength})`;
  }
  if (typeof data === "object") {
    const byteLength = Number(data.byteLength || data.length || 0);
    return `${data.constructor?.name || "Object"}(${Number.isFinite(byteLength) ? byteLength : "?"})`;
  }
  return typeof data;
}

function bufferDataToFloat32Frames(data, encoding) {
  if (!data) {
    return null;
  }
  if (encoding === "int16") {
    if (data instanceof ArrayBuffer) {
      return int16ToFloat32Samples(data);
    }
    if (ArrayBuffer.isView(data)) {
      if (data instanceof Int16Array) {
        const frames = new Float32Array(data.length);
        for (let index = 0; index < data.length; index += 1) {
          frames[index] = data[index] / 32768;
        }
        return frames;
      }
      if (data instanceof Float32Array) {
        return new Float32Array(data);
      }
      const bytes = data.buffer.slice(data.byteOffset, data.byteOffset + data.byteLength);
      return int16ToFloat32Samples(bytes);
    }
  }
  if (data instanceof ArrayBuffer) {
    return new Float32Array(data);
  }
  if (ArrayBuffer.isView(data)) {
    return new Float32Array(data.buffer.slice(data.byteOffset, data.byteOffset + data.byteLength));
  }
  return null;
}

function clamp01(value) {
  return Math.max(0, Math.min(1, Number(value)));
}

function topCandidatesByMagnitude(candidates, count = 3) {
  return [...candidates]
    .sort((a, b) => b.magnitude_dbfs - a.magnitude_dbfs)
    .slice(0, count)
    .map((candidate) => ({
      frequency_hz: candidate.frequency_hz,
      magnitude_dbfs: candidate.magnitude_dbfs,
    }));
}

function computeStability(history) {
  if (!history.length) {
    return null;
  }
  if (history.length < 3) {
    return {
      ok: false,
      stability_score: 0,
      frequency_span_hz: null,
      magnitude_span_db: null,
      sample_count: history.length,
    };
  }
  const frequencies = history.map((entry) => entry.frequency_hz);
  const magnitudes = history.map((entry) => entry.magnitude_dbfs);
  const frequency_span_hz = Math.max(...frequencies) - Math.min(...frequencies);
  const magnitude_span_db = Math.max(...magnitudes) - Math.min(...magnitudes);
  const stability_score = clamp01(1 - frequency_span_hz / 20 - magnitude_span_db / 6);
  return {
    ok: stability_score >= 0.5,
    stability_score,
    frequency_span_hz,
    magnitude_span_db,
    sample_count: history.length,
  };
}

function estimateToneCandidate(samples, sampleRate, frequencyHz) {
  if (!samples.length || !sampleRate || !Number.isFinite(frequencyHz) || frequencyHz <= 0) {
    return null;
  }
  const mean = samples.reduce((sum, sample) => sum + sample, 0) / samples.length;
  let real = 0;
  let imag = 0;
  const angularStep = (2 * Math.PI * frequencyHz) / sampleRate;
  for (let index = 0; index < samples.length; index += 1) {
    const window = 0.5 - 0.5 * Math.cos((2 * Math.PI * index) / Math.max(1, samples.length - 1));
    const value = (samples[index] - mean) * window;
    const angle = angularStep * index;
    real += value * Math.cos(angle);
    imag -= value * Math.sin(angle);
  }
  const magnitude = (2 * Math.sqrt(real * real + imag * imag)) / samples.length;
  return {
    frequency_hz: frequencyHz,
    magnitude_dbfs: 20 * Math.log10(Math.max(magnitude, 1e-6)),
    phase_deg: ((Math.atan2(imag, real) * 180) / Math.PI + 360) % 360,
  };
}

function estimateToneTelemetry(samples, sampleRate, frequencyHz) {
  if (!samples.length || !sampleRate || !Number.isFinite(frequencyHz) || frequencyHz <= 0) {
    return null;
  }
  const exact = estimateToneCandidate(samples, sampleRate, frequencyHz);
  if (!exact) {
    return null;
  }
  const candidates = TARGET_TONE_NEIGHBOR_OFFSETS_HZ.map((offset) => {
    if (offset === 0) {
      return exact;
    }
    return estimateToneCandidate(samples, sampleRate, Math.max(1, frequencyHz + offset));
  }).filter(Boolean);
  const ranked = [...candidates].sort((a, b) => b.magnitude_dbfs - a.magnitude_dbfs);
  const sideCandidates = ranked.filter((candidate) => Math.abs(candidate.frequency_hz - exact.frequency_hz) > 1e-9);
  const bestSide = sideCandidates[0] || null;
  const peak = Math.max(...samples.map((sample) => Math.abs(sample)));
  return {
    frequency_hz: exact.frequency_hz,
    target_frequency_hz: frequencyHz,
    magnitude_dbfs: exact.magnitude_dbfs,
    phase_deg: exact.phase_deg,
    confidence_db: exact.magnitude_dbfs - (bestSide ? bestSide.magnitude_dbfs : exact.magnitude_dbfs),
    window_sec: samples.length / sampleRate,
    top_candidates: topCandidatesByMagnitude(ranked, 5),
    clipping: {
      detected: peak >= 0.98,
      peak_ratio: peak,
      peak_dbfs: 20 * Math.log10(Math.max(peak, 1e-6)),
    },
  };
}

function estimateLowFrequencyTelemetry(samples, sampleRate) {
  if (!samples.length || !sampleRate) {
    return null;
  }
  const mean = samples.reduce((sum, sample) => sum + sample, 0) / samples.length;
  const candidates = [];
  for (let frequency = LOW_FREQ_MIN_HZ; frequency <= LOW_FREQ_MAX_HZ; frequency += LOW_FREQ_STEP_HZ) {
    let real = 0;
    let imag = 0;
    const angularStep = (2 * Math.PI * frequency) / sampleRate;
    for (let index = 0; index < samples.length; index += 1) {
      const window = 0.5 - 0.5 * Math.cos((2 * Math.PI * index) / Math.max(1, samples.length - 1));
      const value = (samples[index] - mean) * window;
      const angle = angularStep * index;
      real += value * Math.cos(angle);
      imag -= value * Math.sin(angle);
    }
    const magnitude = (2 * Math.sqrt(real * real + imag * imag)) / samples.length;
    const phase_deg = ((Math.atan2(imag, real) * 180) / Math.PI + 360) % 360;
    candidates.push({
      frequency_hz: frequency,
      magnitude,
      magnitude_dbfs: 20 * Math.log10(Math.max(magnitude, 1e-6)),
      phase_deg,
    });
  }
  const ranked = [...candidates].sort((a, b) => b.magnitude_dbfs - a.magnitude_dbfs);
  const best = ranked[0] || { frequency_hz: 0, magnitude_dbfs: -120 };
  const second = ranked[1] || { frequency_hz: 0, magnitude_dbfs: -120 };
  const bandLevels = LOW_FREQ_BANDS.map((band) => {
    const bandCandidates = candidates.filter(
      (candidate) => candidate.frequency_hz >= band.low_hz && candidate.frequency_hz <= band.high_hz,
    );
    const bandBest = bandCandidates.length
      ? [...bandCandidates].sort((a, b) => b.magnitude_dbfs - a.magnitude_dbfs)[0]
      : null;
    return {
      name: band.name,
      low_hz: band.low_hz,
      high_hz: band.high_hz,
      magnitude_dbfs: bandBest ? bandBest.magnitude_dbfs : -120,
      frequency_hz: bandBest ? bandBest.frequency_hz : null,
      phase_deg: bandBest ? bandBest.phase_deg : null,
    };
  });
  const peak = Math.max(...samples.map((sample) => Math.abs(sample)));
  const clipped = peak >= 0.98;
  return {
    frequency_hz: best.frequency_hz,
    magnitude_dbfs: best.magnitude_dbfs,
    phase_deg: best.phase_deg,
    confidence_db: best.magnitude_dbfs - second.magnitude_dbfs,
    min_hz: LOW_FREQ_MIN_HZ,
    max_hz: LOW_FREQ_MAX_HZ,
    step_hz: LOW_FREQ_STEP_HZ,
    window_sec: samples.length / sampleRate,
    top_candidates: topCandidatesByMagnitude(ranked, 3),
    band_levels: bandLevels,
    clipping: {
      detected: clipped,
      peak_ratio: peak,
      peak_dbfs: 20 * Math.log10(Math.max(peak, 1e-6)),
    },
  };
}

function MicRecorderHost({
    audioSource,
    micConfig,
    toneBankHz,
    targetToneFrequencyHz,
    serverUrl,
    onStatus,
    setLocalStatus,
    setStarting,
    setStreaming,
    micStatusRef,
    micBufferCountRef,
    micAnalysisSamplesRef,
    sampleClockRef,
    lowFrequencyHistoryRef,
    lastLowFrequencyUpdateRef,
    lastTargetToneUpdateRef,
    lastToneBankUpdateRef,
    targetToneHistoryRef,
    rawCaptureRef,
    lastMicUiUpdateRef,
    currentRawCaptureStatus,
    uploadRawCaptureIfNeeded,
  }) {
      const { stream: micStream } = usePcmMicStream({
        sampleRate: 48000,
        channels: 1,
        encoding: "int16",
        audioSource: micConfig?.audio_source || "default",
        onStatus: (status) => {
          const next = {
            ...micStatusRef.current,
            ok: Boolean(status?.isStreaming),
            is_streaming: Boolean(status?.isStreaming),
            updated_at_ms: Number.isFinite(Number(status?.updatedAtMs)) ? Number(status.updatedAtMs) : Date.now(),
            detail: status?.detail || "Mic meter active",
            stream_heartbeat: {
              active_source_value: Number.isFinite(Number(status?.activeSourceValue)) ? Number(status.activeSourceValue) : null,
              buffer_count: Number.isFinite(Number(status?.bufferCount)) ? Number(status.bufferCount) : null,
              last_buffer_at_ms: Number.isFinite(Number(status?.lastBufferAtMs)) ? Number(status.lastBufferAtMs) : null,
              last_buffer_age_ms: Number.isFinite(Number(status?.lastBufferAgeMs)) ? Number(status.lastBufferAgeMs) : null,
              last_read_bytes: Number.isFinite(Number(status?.lastReadBytes)) ? Number(status.lastReadBytes) : null,
            },
          };
          micStatusRef.current = next;
          if (!status?.isStreaming) {
            sampleClockRef.current.id = null;
          }
          setLocalStatus(next);
          onStatus(next);
        },
        onBuffer: (buffer) => {
          micBufferCountRef.current += 1;
          const sampleRate = Number(buffer.sampleRate || 48000);
          const analysisSampleRate = sampleRate / LOW_FREQ_DECIMATION;
          const bufferDataDescription = describeAudioBufferData(buffer.data);
          let frames = null;
          try {
            frames = bufferDataToFloat32Frames(buffer.data, "int16");
          } catch (error) {
            console.log(
              `[mic-buffer] event=${micBufferCountRef.current} parse_error=${String(error?.message || error)} data=${bufferDataDescription}`,
            );
            return;
          }
          if (!frames || !frames.length) {
            console.log(
              `[mic-buffer] event=${micBufferCountRef.current} frames=0 sample_rate=${sampleRate} data=${bufferDataDescription}`,
            );
            return;
          }
          const levels = rmsDbfsFromFloat32(frames);
          if (micBufferCountRef.current <= 5 || micBufferCountRef.current % 50 === 0) {
            console.log(
              `[mic-buffer] event=${micBufferCountRef.current} frames=${frames.length} sample_rate=${sampleRate} data=${bufferDataDescription}`,
            );
          }
          const analysisSamples = micAnalysisSamplesRef.current;
          const clock = sampleClockRef.current;
          if (clock.id === null || clock.source !== audioSource) {
            clock.id = `${Date.now()}`;
            clock.source = audioSource;
            clock.total = 0;
            clock.offset = 0;
            analysisSamples.length = 0;
          }
          const decimated = decimate(frames, LOW_FREQ_DECIMATION, clock.offset);
          clock.offset = decimated.nextOffset;
          clock.total += decimated.samples.length;
          for (const sample of decimated.samples) {
            analysisSamples.push(sample);
          }
          const maxSamples = Math.floor(analysisSampleRate * LOW_FREQ_WINDOW_SEC);
          if (analysisSamples.length > maxSamples) {
            analysisSamples.splice(0, analysisSamples.length - maxSamples);
          }
          let lowFrequencyTelemetry = micStatusRef.current.low_frequency_telemetry || null;
          let targetToneTelemetry = micStatusRef.current.target_tone_telemetry || null;
          if (
            analysisSamples.length >= analysisSampleRate * 0.5 &&
            Date.now() - lastLowFrequencyUpdateRef.current > LOW_FREQ_UPDATE_MS
          ) {
            lastLowFrequencyUpdateRef.current = Date.now();
            const lowFrequencyEstimate = estimateLowFrequencyTelemetry(analysisSamples, analysisSampleRate);
            if (lowFrequencyEstimate) {
              const history = lowFrequencyHistoryRef.current;
              history.push({
                frequency_hz: lowFrequencyEstimate.frequency_hz,
                magnitude_dbfs: lowFrequencyEstimate.magnitude_dbfs,
                confidence_db: lowFrequencyEstimate.confidence_db,
              });
              while (history.length > 4) {
                history.shift();
              }
              lowFrequencyTelemetry = {
                ...lowFrequencyEstimate,
                stability: computeStability(history),
                updated_at_ms: Date.now(),
              };
            }
          }
          let toneBankTelemetry = micStatusRef.current.tone_bank_telemetry || null;
          const bankSize = Math.floor(analysisSampleRate * TONE_BANK_WINDOW_SEC);
          if (!toneBankHz.length) {
            toneBankTelemetry = null;
          } else if (
            analysisSamples.length >= bankSize &&
            Date.now() - lastToneBankUpdateRef.current > TONE_BANK_UPDATE_MS
          ) {
            lastToneBankUpdateRef.current = Date.now();
            const windowStartSample = clock.total - bankSize;
            toneBankTelemetry = {
              sample_clock_id: clock.id,
              window_start_sample: windowStartSample,
              window_sample_rate_hz: analysisSampleRate,
              window_sec: bankSize / analysisSampleRate,
              tones: toneBank(analysisSamples.slice(-bankSize), analysisSampleRate, toneBankHz, windowStartSample),
              updated_at_ms: Date.now(),
            };
            void fetch(`${String(serverUrl).trim().replace(/\/+$/, "")}/api/tone-bank`, {
              method: "POST",
              headers: { "Content-Type": "application/json" },
              body: JSON.stringify(toneBankTelemetry),
            }).catch(() => {});
          }
          const targetFrequencyHz = Number(targetToneFrequencyHz);
          if (Number.isFinite(targetFrequencyHz) && targetFrequencyHz > 0) {
            if (Date.now() - lastTargetToneUpdateRef.current > LOW_FREQ_UPDATE_MS) {
              lastTargetToneUpdateRef.current = Date.now();
              const targetToneEstimate = estimateToneTelemetry(analysisSamples, analysisSampleRate, targetFrequencyHz);
              if (targetToneEstimate) {
                const history = targetToneHistoryRef.current;
                history.push({
                  frequency_hz: targetToneEstimate.frequency_hz,
                  magnitude_dbfs: targetToneEstimate.magnitude_dbfs,
                  confidence_db: targetToneEstimate.confidence_db,
                });
                while (history.length > TONE_HISTORY_MAX) {
                  history.shift();
                }
                const windowStartSample = clock.total - analysisSamples.length;
                targetToneTelemetry = {
                  ...targetToneEstimate,
                  sample_clock_id: clock.id,
                  window_start_sample: windowStartSample,
                  window_sample_rate_hz: analysisSampleRate,
                  reference_phase_deg: referencePhaseDeg(
                    targetToneEstimate.phase_deg,
                    targetFrequencyHz,
                    windowStartSample,
                    analysisSampleRate,
                  ),
                  stability: computeStability(history),
                  updated_at_ms: Date.now(),
                };
              }
            }
          } else {
            targetToneTelemetry = null;
          }
          const rawCapture = rawCaptureRef.current;
          if (rawCapture.capture_id && !rawCapture.uploaded) {
            const rawSamples = rawCapture.samples;
            if (!rawCapture.first_buffer_logged && frames.length > 0) {
              rawCapture.first_buffer_logged = true;
              console.log(
                `[raw-capture] first buffer ${rawCapture.capture_id} (${frames.length} frames)`,
              );
            }
            const targetSampleCount = Math.max(1, rawCapture.target_sample_count || 0);
            const remaining = targetSampleCount - rawSamples.length;
            if (remaining > 0) {
              const chunk = Array.from(frames.slice(0, Math.min(frames.length, remaining)));
              rawSamples.push(...chunk);
              if (rawSamples.length >= targetSampleCount && !rawCapture.uploading) {
                void uploadRawCaptureIfNeeded(rawCapture);
              }
            }
            const uploadAfterMs = Number(rawCapture.upload_after_ms || 0);
            if (
              !rawCapture.uploading
              && rawSamples.length > 0
              && uploadAfterMs > 0
              && Date.now() >= uploadAfterMs
            ) {
              void uploadRawCaptureIfNeeded(rawCapture);
            }
          }
          const next = {
            ok: true,
            rms_dbfs: levels.rms_dbfs,
            peak_dbfs: levels.peak_dbfs,
            sample_rate: sampleRate,
            updated_at_ms: Date.now(),
            detail: "Mic meter active",
            is_streaming: true,
            active_mic_config: micConfig || { audio_source: "default" },
            audio_effects: {
              agc_enabled: false,
              ns_enabled: false,
              aec_enabled: false,
            },
            low_frequency_estimate: lowFrequencyTelemetry ? {
              frequency_hz: lowFrequencyTelemetry.frequency_hz,
              magnitude_dbfs: lowFrequencyTelemetry.magnitude_dbfs,
              confidence_db: lowFrequencyTelemetry.confidence_db,
              phase_deg: lowFrequencyTelemetry.phase_deg,
            } : null,
            low_frequency_telemetry: lowFrequencyTelemetry,
            target_tone_estimate: targetToneTelemetry ? {
              frequency_hz: targetToneTelemetry.frequency_hz,
              target_frequency_hz: targetToneTelemetry.target_frequency_hz,
              magnitude_dbfs: targetToneTelemetry.magnitude_dbfs,
              confidence_db: targetToneTelemetry.confidence_db,
              phase_deg: targetToneTelemetry.phase_deg,
            } : null,
            target_tone_telemetry: targetToneTelemetry,
            tone_bank_telemetry: toneBankTelemetry,
            raw_audio_capture: currentRawCaptureStatus(),
          };
          micStatusRef.current = next;
          if (Date.now() - lastMicUiUpdateRef.current > 250) {
            lastMicUiUpdateRef.current = Date.now();
            setLocalStatus(next);
            onStatus(next);
          }
        },
      });

      useEffect(() => {
        let cancelled = false;

        async function startMicMeter() {
          try {
            const permission = await requestRecordingPermissionsAsync();
            if (!permission.granted) {
              const next = {
                ok: false,
                rms_dbfs: -120,
                peak_dbfs: -120,
                sample_rate: 48000,
                updated_at_ms: Date.now(),
                detail: "Microphone permission denied",
                is_streaming: false,
                raw_audio_capture: currentRawCaptureStatus(),
              };
              micStatusRef.current = next;
              setLocalStatus(next);
              onStatus(next);
              setStarting(false);
              return;
            }

            await setAudioModeAsync({
              allowsRecording: true,
              playsInSilentMode: true,
              shouldPlayInBackground: false,
              interruptionMode: "mixWithOthers",
            });
            if (!cancelled) {
              await micStream.start();
              setStreaming(true);
              const warmup = {
                ok: true,
                rms_dbfs: -120,
                peak_dbfs: -120,
                sample_rate: 48000,
                updated_at_ms: Date.now(),
                detail: "Mic meter warming up...",
                is_streaming: true,
                active_mic_config: { audio_source: audioSource },
                audio_effects: { agc_enabled: false, ns_enabled: false, aec_enabled: false },
                raw_audio_capture: currentRawCaptureStatus(),
              };
              micStatusRef.current = warmup;
              setLocalStatus(warmup);
              onStatus(warmup);
            }
          } catch (error) {
            const next = {
              ok: false,
              rms_dbfs: -120,
              peak_dbfs: -120,
              sample_rate: 48000,
              updated_at_ms: Date.now(),
              detail: `Mic meter failed: ${String(error?.message || error)}`,
              is_streaming: false,
              raw_audio_capture: currentRawCaptureStatus(),
            };
            micStatusRef.current = next;
            setLocalStatus(next);
            onStatus(next);
          } finally {
            if (!cancelled) {
              setStarting(false);
            }
          }
        }

        void startMicMeter();
        return () => {
          cancelled = true;
          try {
            micStream.stop();
          } catch {
            // Stream may already be stopped during hot reload.
          }
        };
      }, [micStream, onStatus]);

      useEffect(() => {
        if (!micStream || typeof micStream.setAudioSource !== "function") {
          return;
        }
        try {
          // Reconfigure the same AudioRecord for the new source; do not recreate the host.
          void micStream.setAudioSource(micConfig?.audio_source || "default");
        } catch (error) {
          console.log(
            `[mic-source] setAudioSource failed for ${micConfig?.audio_source || "default"}: ${String(error?.message || error)}`,
          );
        }
      }, [micStream, micConfig?.audio_source]);
}

function MicMeterPanel({ onStatus, serverUrl, toneBankHz, targetToneFrequencyHz, rawCaptureConfig, rawCaptureConfigKey, micConfig }) {
  const [localStatus, setLocalStatus] = useState({
    ok: false,
    rms_dbfs: -120,
    peak_dbfs: -120,
    sample_rate: 48000,
    updated_at_ms: null,
    detail: "Starting mic meter...",
    raw_audio_capture: null,
  });
  const [starting, setStarting] = useState(true);
  const [streaming, setStreaming] = useState(false);
  const lastMicUiUpdateRef = useRef(0);
  const micStatusRef = useRef(localStatus);
  const micAnalysisSamplesRef = useRef([]);
  // Running count of analysed samples. A new id means phases are not comparable.
  const sampleClockRef = useRef({ id: null, source: null, total: 0, offset: 0 });
  const lastLowFrequencyUpdateRef = useRef(0);
  const lowFrequencyHistoryRef = useRef([]);
  const lastTargetToneUpdateRef = useRef(0);
  const lastToneBankUpdateRef = useRef(0);
  const targetToneHistoryRef = useRef([]);
  const micBufferCountRef = useRef(0);
  const rawCaptureRef = useRef({
    capture_id: null,
    label: null,
    artifact: null,
    wav_path: null,
    metadata_path: null,
    sample_rate: 48000,
    target_sample_count: 0,
    upload_after_ms: null,
    samples: [],
    uploading: false,
    uploaded: false,
    error: null,
    started_at_ms: null,
    completed_at_ms: null,
    first_buffer_logged: false,
  });
  const lastRawCaptureLogKeyRef = useRef("");

  function currentRawCaptureStatus() {
    if (!rawCaptureRef.current.capture_id) {
      return null;
    }
    return {
      ok: Boolean(rawCaptureRef.current.uploaded) && !rawCaptureRef.current.error,
      capture_id: rawCaptureRef.current.capture_id,
      label: rawCaptureRef.current.label,
      artifact: rawCaptureRef.current.artifact,
      wav_path: rawCaptureRef.current.wav_path,
      metadata_path: rawCaptureRef.current.metadata_path,
      sample_rate: rawCaptureRef.current.sample_rate,
      sample_count: rawCaptureRef.current.samples.length,
      target_sample_count: rawCaptureRef.current.target_sample_count,
      upload_after_ms: rawCaptureRef.current.upload_after_ms,
      started_at_ms: rawCaptureRef.current.started_at_ms,
      completed_at_ms: rawCaptureRef.current.completed_at_ms,
      uploading: rawCaptureRef.current.uploading,
      uploaded: rawCaptureRef.current.uploaded,
      error: rawCaptureRef.current.error,
      armed: !rawCaptureRef.current.uploaded && !rawCaptureRef.current.error,
    };
  }

  function resetRawCapture(config) {
    if (!config) {
      console.log("[raw-capture] disabled");
      rawCaptureRef.current = {
        capture_id: null,
        label: null,
        artifact: null,
        wav_path: null,
        metadata_path: null,
        sample_rate: 48000,
        target_sample_count: 0,
        upload_after_ms: null,
        samples: [],
        uploading: false,
        uploaded: false,
        error: null,
        started_at_ms: null,
        completed_at_ms: null,
        first_buffer_logged: false,
      };
      return null;
    }
    console.log(
      `[raw-capture] armed ${config.capture_id} (${config.label}) ${config.target_sample_count} samples @ ${config.sample_rate} Hz`,
    );
    const armedStatus = {
      ...micStatusRef.current,
      raw_audio_capture: {
        ok: false,
        capture_id: config.capture_id,
        label: config.label,
        artifact: null,
        wav_path: null,
        metadata_path: null,
        sample_rate: config.sample_rate,
        sample_count: 0,
        target_sample_count: config.target_sample_count,
        started_at_ms: Date.now(),
        completed_at_ms: null,
        uploaded: false,
        uploading: false,
        upload_error: null,
        armed: true,
      },
    };
      const next = {
        capture_id: config.capture_id,
        label: config.label,
        sample_rate: config.sample_rate,
        target_sample_count: config.target_sample_count,
        upload_after_ms: Date.now() + Math.max(1000, (Number(config.target_duration_sec) + 1.0) * 1000),
        samples: [],
        uploading: false,
        uploaded: false,
        error: null,
        started_at_ms: Date.now(),
        completed_at_ms: null,
        first_buffer_logged: false,
      };
    rawCaptureRef.current = next;
    micStatusRef.current = armedStatus;
    setLocalStatus(armedStatus);
    onStatus(armedStatus);
    return next;
  }

  async function uploadRawCaptureIfNeeded(capture, { force = false } = {}) {
    if (
      !capture
      || capture.uploaded
      || capture.uploading
      || !capture.capture_id
      || !capture.samples.length
    ) {
      return;
    }
    if (!force && capture.samples.length < capture.target_sample_count) {
      return;
    }
    console.log(
      `[raw-capture] upload start ${capture.capture_id} (${capture.samples.length}/${capture.target_sample_count})`,
    );
    console.log(
      `[raw-capture] uploading ${capture.capture_id} (${capture.samples.length}/${capture.target_sample_count})`,
    );
    capture.uploading = true;
    capture.error = null;
    const pending = {
      ...micStatusRef.current,
      raw_audio_capture: {
        ok: false,
        capture_id: capture.capture_id,
        label: capture.label,
        sample_rate: capture.sample_rate,
        sample_count: capture.samples.length,
        target_sample_count: capture.target_sample_count,
        upload_after_ms: capture.upload_after_ms,
        started_at_ms: capture.started_at_ms,
        completed_at_ms: null,
        uploaded: false,
        uploading: true,
        upload_error: null,
      },
    };
    micStatusRef.current = pending;
    setLocalStatus(pending);
    onStatus(pending);
    const payload = {
      capture_id: capture.capture_id,
      label: capture.label,
      sample_rate: capture.sample_rate,
      samples: capture.samples,
    };
    try {
      const response = await fetch(`${serverUrl}/api/phone-raw-audio`, {
        method: "POST",
        headers: {
          Accept: "application/json",
          "Content-Type": "application/json",
        },
        body: JSON.stringify(payload),
      });
      if (!response.ok) {
        throw new Error(`HTTP ${response.status}`);
      }
      const data = await response.json();
      capture.uploaded = true;
      capture.completed_at_ms = Date.now();
      capture.error = null;
      capture.artifact = data?.capture?.artifact || null;
      capture.wav_path = data?.capture?.wav_path || null;
      capture.metadata_path = data?.capture?.metadata_path || null;
      console.log(`[raw-capture] upload ok ${capture.capture_id}`);
      const next = {
        ...micStatusRef.current,
        raw_audio_capture: {
          ok: true,
          capture_id: capture.capture_id,
          label: capture.label,
          sample_rate: capture.sample_rate,
          sample_count: capture.samples.length,
          target_sample_count: capture.target_sample_count,
          upload_after_ms: capture.upload_after_ms,
          started_at_ms: capture.started_at_ms,
          completed_at_ms: capture.completed_at_ms,
          uploaded: true,
          upload_error: null,
          artifact: capture.artifact,
          wav_path: capture.wav_path,
          metadata_path: capture.metadata_path,
        },
      };
      micStatusRef.current = next;
      setLocalStatus(next);
      onStatus(next);
    } catch (error) {
      capture.error = String(error?.message || error);
      console.error(`[raw-capture] upload failed for ${capture.capture_id}: ${capture.error}`);
      const next = {
        ...micStatusRef.current,
        raw_audio_capture: {
          ok: false,
          capture_id: capture.capture_id,
          label: capture.label,
          sample_rate: capture.sample_rate,
          sample_count: capture.samples.length,
          target_sample_count: capture.target_sample_count,
          upload_after_ms: capture.upload_after_ms,
          started_at_ms: capture.started_at_ms,
          completed_at_ms: null,
          uploaded: false,
          upload_error: capture.error,
        },
      };
      micStatusRef.current = next;
      setLocalStatus(next);
      onStatus(next);
    } finally {
      capture.uploading = false;
    }
  }

  useEffect(() => {
    targetToneHistoryRef.current = [];
    lastTargetToneUpdateRef.current = 0;
  }, [targetToneFrequencyHz]);

  useEffect(() => {
    const normalized = rawCaptureConfig;
    const logKey = `${rawCaptureConfigKey}:${normalized ? normalized.capture_id : "disabled"}`;
    if (lastRawCaptureLogKeyRef.current !== logKey) {
      lastRawCaptureLogKeyRef.current = logKey;
      console.log(
        `[raw-capture] config ${normalized ? "received" : "cleared"} key=${rawCaptureConfigKey} capture=${normalized ? normalized.capture_id : "<none>"}`,
      );
    }
    resetRawCapture(normalized);
    if (!normalized) {
      return undefined;
    }
    const flushAfterMs = Math.max(1000, (normalized.target_duration_sec + 1.0) * 1000);
    const timer = setTimeout(() => {
      void uploadRawCaptureIfNeeded(rawCaptureRef.current, { force: true });
    }, flushAfterMs);
    return () => {
      clearTimeout(timer);
      void uploadRawCaptureIfNeeded(rawCaptureRef.current, { force: true });
    };
  }, [rawCaptureConfigKey]);

  return (
    <>
      <MicRecorderHost
        audioSource={micConfig?.audio_source || "default"}
        micConfig={micConfig}
        targetToneFrequencyHz={targetToneFrequencyHz}
        toneBankHz={toneBankHz}
        serverUrl={serverUrl}
        onStatus={onStatus}
        setLocalStatus={setLocalStatus}
        setStarting={setStarting}
        setStreaming={setStreaming}
        micStatusRef={micStatusRef}
        micBufferCountRef={micBufferCountRef}
        micAnalysisSamplesRef={micAnalysisSamplesRef}
        sampleClockRef={sampleClockRef}
        lowFrequencyHistoryRef={lowFrequencyHistoryRef}
        lastLowFrequencyUpdateRef={lastLowFrequencyUpdateRef}
        lastTargetToneUpdateRef={lastTargetToneUpdateRef}
        lastToneBankUpdateRef={lastToneBankUpdateRef}
        targetToneHistoryRef={targetToneHistoryRef}
        rawCaptureRef={rawCaptureRef}
        lastMicUiUpdateRef={lastMicUiUpdateRef}
        currentRawCaptureStatus={currentRawCaptureStatus}
        uploadRawCaptureIfNeeded={uploadRawCaptureIfNeeded}
      />
      <View style={styles.micMeterPanel}>
      <View style={styles.rowBetween}>
        <Text style={styles.commandLine}>Mic meter: {localStatus.detail}</Text>
        <Text style={styles.commandLine}>{starting ? "starting" : streaming ? "streaming" : "idle"}</Text>
      </View>
      <Text style={styles.commandLine}>
        Low freq: {localStatus.low_frequency_estimate ? `${localStatus.low_frequency_estimate.frequency_hz.toFixed(0)} Hz, ${localStatus.low_frequency_estimate.magnitude_dbfs.toFixed(1)} dBFS, confidence ${localStatus.low_frequency_estimate.confidence_db.toFixed(1)} dB` : "<warming>"}
      </Text>
      <Text style={styles.commandLine}>
        Phone reference tone: {localStatus.target_tone_estimate ? `${localStatus.target_tone_estimate.target_frequency_hz.toFixed(0)} Hz target, ${localStatus.target_tone_estimate.magnitude_dbfs.toFixed(1)} dBFS, confidence ${localStatus.target_tone_estimate.confidence_db.toFixed(1)} dB` : "<idle>"}
      </Text>
      <Text style={styles.commandLine}>
        Raw capture: {localStatus.raw_audio_capture ? `${localStatus.raw_audio_capture.capture_id} ${localStatus.raw_audio_capture.sample_count}/${localStatus.raw_audio_capture.target_sample_count} ${localStatus.raw_audio_capture.uploaded ? "uploaded" : localStatus.raw_audio_capture.uploading ? "uploading" : localStatus.raw_audio_capture.error ? "error" : "armed"}` : "<idle>"}
      </Text>
      <Text style={styles.commandLine}>
        Mic stream: {localStatus.ok ? "streaming" : "stopped"} | Source: {micConfig?.audio_source || "default"}
      </Text>
    </View>
    </>
  );
}

export default function App() {
  const [serverUrl, setServerUrl] = useState(DEFAULT_SERVER_URL);
  const [serverInput, setServerInput] = useState(DEFAULT_SERVER_URL);
  const [connectionState, setConnectionState] = useState("idle");
  const [connectionDetail, setConnectionDetail] = useState("Set the Mac server URL and press Connect. Audio primes automatically.");
  const [currentState, setCurrentState] = useState(null);
  const [audioPrimed, setAudioPrimed] = useState(false);
  const [playing, setPlaying] = useState(false);
  const [lastError, setLastError] = useState("");
  const [lastStateRefreshAt, setLastStateRefreshAt] = useState(null);
  const [lastCommandChangeAt, setLastCommandChangeAt] = useState(null);
  const [micStatus, setMicStatus] = useState({
    ok: false,
    rms_dbfs: -120,
    peak_dbfs: -120,
    sample_rate: 48000,
    updated_at_ms: null,
    detail: "Mic meter disabled while we stabilize the phone app.",
    raw_audio_capture: null,
  });
  const [mediaVolumeStatus, setMediaVolumeStatus] = useState({
    ok: false,
    detail: "Media volume calibration not run yet.",
    stream: "STREAM_MUSIC",
    requested_steps_from_min: 0,
    min_volume: null,
    max_volume: null,
    initial_volume: null,
    target_volume: null,
    final_volume: null,
    settle_ms: null,
    method: null,
    method_detail: null,
    command_id: null,
  });
  const [micMeterEnabled, setMicMeterEnabled] = useState(false);

  const player = useAudioPlayer(null);
  const activeCommandIdRef = useRef(null);
  const lastSeenRevisionRef = useRef(-1);
  const currentStateRef = useRef(currentState);
  const audioPrimedRef = useRef(false);
  const audioPrimePromiseRef = useRef(null);
  const playingRef = useRef(false);
  const micStatusRef = useRef(micStatus);
  const mediaVolumeStatusRef = useRef(mediaVolumeStatus);
  const pcmRuntimeInfoRef = useRef({
    js_marker: PCM_MIC_JS_MARKER,
    expected_native_marker: PCM_MIC_EXPECTED_NATIVE_MARKER,
    native_marker: null,
    native_available: false,
    error: "pending",
  });

  useEffect(() => {
    micStatusRef.current = micStatus;
  }, [micStatus]);

  useEffect(() => {
    currentStateRef.current = currentState;
  }, [currentState]);

  useEffect(() => {
    mediaVolumeStatusRef.current = mediaVolumeStatus;
  }, [mediaVolumeStatus]);

  useEffect(() => {
    let cancelled = false;
    async function loadPcmRuntimeInfo() {
      const info = await getPcmMicRuntimeInfo();
      if (!cancelled) {
        pcmRuntimeInfoRef.current = info;
      }
    }
    void loadPcmRuntimeInfo();
    return () => {
      cancelled = true;
    };
  }, []);

  async function stopPlayback() {
    activeCommandIdRef.current = null;
    playingRef.current = false;
    setPlaying(false);
    player.loop = false;
    player.pause();
  }

  async function setMediaVolumeFromCommand(command) {
    const native = NativeModules.PhoneMediaVolume;
    const steps = mediaVolumeStepsFromMin(command);
    if (!native || typeof native.setMediaVolumeStepsFromMin !== "function") {
      const next = {
        ok: false,
        detail: "PhoneMediaVolume native module unavailable",
        stream: "STREAM_MUSIC",
        requested_steps_from_min: steps ?? 0,
        min_volume: null,
        max_volume: null,
        initial_volume: null,
        target_volume: null,
        final_volume: null,
        settle_ms: Number(command?.settle_ms ?? 100),
        method: "unavailable",
        method_detail: null,
        command_id: command?.command_id || null,
      };
      mediaVolumeStatusRef.current = next;
      setMediaVolumeStatus(next);
      return next;
    }
    try {
      const raw = await native.setMediaVolumeStepsFromMin(
        Number.isFinite(steps) ? Math.trunc(steps) : 0,
        Number.isFinite(Number(command?.settle_ms)) ? Math.trunc(Number(command.settle_ms)) : 100,
      );
      const next = normalizeMediaVolumeResult(raw) || {
        ok: false,
        detail: "native module returned no result",
      };
      const withCommand = {
        ...next,
        command_id: command?.command_id || next.command_id || null,
      };
      mediaVolumeStatusRef.current = withCommand;
      setMediaVolumeStatus(withCommand);
      return withCommand;
    } catch (error) {
      const next = {
        ok: false,
        detail: String(error?.message || error),
        stream: "STREAM_MUSIC",
        requested_steps_from_min: steps ?? 0,
        min_volume: null,
        max_volume: null,
        initial_volume: null,
        target_volume: null,
        final_volume: null,
        settle_ms: Number(command?.settle_ms ?? 100),
        method: "error",
        method_detail: String(error?.message || error),
        command_id: command?.command_id || null,
      };
      mediaVolumeStatusRef.current = next;
      setMediaVolumeStatus(next);
      return next;
    }
  }

  async function sendHeartbeat(url, state) {
    try {
      const micStatus = micStatusRef.current || {};
      const micMeterFresh = isMicMeterFresh(micStatus);
      const micMeter = {
        ...micStatus,
        ok: Boolean(micStatus.ok),
        is_streaming: typeof micStatus.is_streaming === "boolean" ? micStatus.is_streaming : Boolean(micStatus.ok),
      };
      await fetch(`${url}/api/phone-heartbeat`, {
        method: "POST",
        headers: {
          Accept: "application/json",
          "Content-Type": "application/json",
        },
        body: JSON.stringify({
          app_marker: APP_RUNTIME_MARKER,
          pcm_mic_js_marker: PCM_MIC_JS_MARKER,
          pcm_mic_native_marker: pcmRuntimeInfoRef.current?.native_marker || null,
          pcm_mic_runtime: pcmRuntimeInfoRef.current,
          screen: "phone-noise-source",
          connection_state: "connected",
          audio_primed: audioPrimedRef.current,
          playing: playingRef.current,
          server_url: url,
          revision: Number(state?.revision ?? -1),
          current_command_kind: state?.current_command?.kind || "unknown",
          mic_meter: {
            ...micMeter,
            low_frequency_estimate: micMeter.low_frequency_estimate || null,
            low_frequency_telemetry: micMeter.low_frequency_telemetry || null,
            raw_audio_capture: micMeter.raw_audio_capture || null,
            active_mic_config: micMeter.active_mic_config || null,
            audio_effects: micMeter.audio_effects || null,
            freshness_ok: micMeterFresh,
          },
          media_volume: mediaVolumeStatusRef.current,
        }),
      });
    } catch {
      // Heartbeat is best-effort; the main state poll still drives the UI.
    }
  }

  async function playCommand(command) {
    if (!isPlayToneCommand(command) || !command.audio_url) {
      return;
    }
    if (!audioPrimedRef.current) {
      try {
        await primeAudio(true);
      } catch (error) {
        setConnectionDetail("Audio is not primed yet. Tap Prime Audio once, then the Mac can drive playback.");
        return;
      }
    }

    if (activeCommandIdRef.current === command.command_id && playingRef.current) {
      return;
    }

    await stopPlayback();
    setConnectionDetail(`Loading tone from ${command.audio_url}`);
    player.replace(command.audio_url);
    player.loop = true;
    player.play();
    activeCommandIdRef.current = command.command_id;
    playingRef.current = true;
    setPlaying(true);
    setConnectionDetail(`Playing ${Number(command.frequency_hz).toFixed(1)} Hz tone`);
  }

  async function primeAudio(auto = false) {
    if (audioPrimedRef.current) {
      return;
    }
    if (audioPrimePromiseRef.current) {
      return audioPrimePromiseRef.current;
    }

    const primePromise = (async () => {
      try {
        setConnectionDetail(auto ? "Priming audio automatically..." : "Priming audio...");
        await setAudioModeAsync({
          allowsRecording: true,
          playsInSilentMode: true,
          shouldPlayInBackground: false,
          interruptionMode: "doNotMix",
        });
        audioPrimedRef.current = true;
        setAudioPrimed(true);
        setConnectionDetail(
          auto
            ? "Audio primed automatically. Leave this screen open while the Mac runs a measurement."
            : "Audio primed. Leave this screen open while the Mac runs a measurement.",
        );

        if (isPlayToneCommand(currentState?.current_command)) {
          await playCommand(currentState.current_command);
        }
      } catch (error) {
        setLastError(String(error?.message || error));
        setConnectionDetail(
          auto
            ? "Auto-priming audio failed. Tap Prime audio to try again."
            : "Audio priming failed. Tap Prime audio to try again.",
        );
        throw error;
      } finally {
        audioPrimePromiseRef.current = null;
      }
    })();

    audioPrimePromiseRef.current = primePromise;
    return primePromise;
  }

  function setMicMeterFromCommand(enabled) {
    setMicMeterEnabled(Boolean(enabled));
    if (!enabled) {
      const next = {
        ok: false,
        rms_dbfs: -120,
        peak_dbfs: -120,
        sample_rate: 48000,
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
      micStatusRef.current = next;
      setMicStatus(next);
    }
    setConnectionDetail(
      enabled
        ? "Mic meter enabled from the Mac control path."
        : "Mic meter disabled from the Mac control path.",
    );
  }

  useEffect(() => {
    void primeAudio(true).catch(() => {});
  }, []);

  async function refreshState(url) {
    try {
      const response = await fetch(`${url}/api/state`, {
        headers: {
          Accept: "application/json",
        },
      });
      if (!response.ok) {
        throw new Error(`HTTP ${response.status}`);
      }
      const state = await response.json();
      setCurrentState(state);
      setLastStateRefreshAt(new Date());
      setConnectionState("connected");
      setLastError("");
      setConnectionDetail(`Connected to ${state.base_url}. Revision ${state.revision}.`);
      void sendHeartbeat(url, state);

      const revision = Number(state.revision ?? -1);
      if (revision !== lastSeenRevisionRef.current) {
        lastSeenRevisionRef.current = revision;
        setLastCommandChangeAt(new Date());
        if (isPlayToneCommand(state.current_command)) {
          await playCommand(state.current_command);
        } else if (state.current_command?.kind === "enable_mic_meter") {
          setMicMeterFromCommand(true);
        } else if (state.current_command?.kind === "disable_mic_meter") {
          setMicMeterFromCommand(false);
        } else if (isMediaVolumeCommand(state.current_command)) {
          await setMediaVolumeFromCommand(state.current_command);
        } else if (state.current_command?.kind === "stop") {
          await stopPlayback();
          setConnectionDetail("Received stop command from Mac.");
        }
      }
      return state;
    } catch (error) {
      setConnectionState("disconnected");
      setLastError(String(error?.message || error));
      return null;
    }
  }

  useEffect(() => {
    let cancelled = false;
    let es = null;
    let pollTimer = null;
    let heartbeatTimer = null;
    let backoffMs = 1000;

    function applyState(state) {
      // Reuse the existing refresh logic by faking an HTTP response object.
      // refreshState reads the body via response.json() and runs the side
      // effects (setCurrentState, setMicMeterFromCommand, etc.). We pass the
      // parsed object directly so the heartbeat path still works.
      const fake = {
        ok: true,
        status: 200,
        headers: { get: () => "application/json" },
        json: async () => state,
        text: async () => JSON.stringify(state),
      };
      // refreshState is async; mirror the relevant parts inline.
      setCurrentState(state);
      setLastStateRefreshAt(new Date());
      setConnectionState("connected");
      setLastError("");
      setConnectionDetail(`Connected to ${state.base_url}. Revision ${state.revision}.`);
      void sendHeartbeat(normalizeUrl(serverUrl), state);
      const revision = Number(state.revision ?? -1);
      if (revision !== lastSeenRevisionRef.current) {
        lastSeenRevisionRef.current = revision;
        setLastCommandChangeAt(new Date());
        const url = normalizeUrl(serverUrl);
        if (isPlayToneCommand(state.current_command)) {
          void playCommand(state.current_command);
        } else if (state.current_command?.kind === "enable_mic_meter") {
          setMicMeterFromCommand(true);
        } else if (state.current_command?.kind === "disable_mic_meter") {
          setMicMeterFromCommand(false);
        } else if (isMediaVolumeCommand(state.current_command)) {
          void setMediaVolumeFromCommand(state.current_command);
        } else if (state.current_command?.kind === "stop") {
          void stopPlayback();
          setConnectionDetail("Received stop command from Mac.");
        }
      }
    }

    async function start() {
      const url = normalizeUrl(serverUrl);
      if (!url || cancelled) {
        return;
      }
      // Initial fetch to seed the UI.
      try {
        await refreshState(url);
      } catch (error) {
        // refreshState already updates connectionState on failure.
      }
      if (cancelled) {
        return;
      }
      // Open the SSE stream. EventSource handles reconnect internally; we use
      // its onerror handler to fall back to polling if the connection cannot
      // be established (e.g. older server build).
      const streamUrl = `${url}/api/state-stream`;
      try {
        es = new EventSource(streamUrl);
        es.addEventListener("snapshot", (event) => {
          if (cancelled) {
            return;
          }
          try {
            const data = JSON.parse(event.data);
            applyState(data);
            backoffMs = 1000;
          } catch (error) {
            console.log(`[state-stream] bad snapshot: ${String(error?.message || error)}`);
          }
        });
        es.onerror = () => {
          if (cancelled || !es) {
            return;
          }
          console.log("[state-stream] error, falling back to polling");
          try {
            es.close();
          } catch {
            // ignore
          }
          es = null;
          // Slow polling fallback so the UI still updates if SSE is unavailable.
          pollTimer = setInterval(async () => {
            if (cancelled) {
              return;
            }
            const ok = await refreshState(url);
            if (ok) {
              backoffMs = Math.min(backoffMs * 2, 10000);
            }
          }, Math.max(backoffMs, 1000));
        };
      } catch (error) {
        // EventSource constructor failed; use polling.
        pollTimer = setInterval(() => {
          if (cancelled) {
            return;
          }
          void refreshState(url);
        }, 1000);
      }

      heartbeatTimer = setInterval(() => {
        if (cancelled) {
          return;
        }
        void sendHeartbeat(url, currentStateRef.current);
      }, 1000);
    }

    void start();
    return () => {
      cancelled = true;
      if (es) {
        try {
          es.close();
        } catch {
          // ignore
        }
        es = null;
      }
      if (pollTimer) {
        clearInterval(pollTimer);
        pollTimer = null;
      }
      if (heartbeatTimer) {
        clearInterval(heartbeatTimer);
        heartbeatTimer = null;
      }
      void stopPlayback();
    };
    // Intentionally only react to the server URL.
  }, [serverUrl]);

  const stateSummary = currentState?.current_command || null;
  const targetToneFrequencyHz = micMeterToneFrequencyHz(currentState?.current_command);
  const rawCaptureConfig = isMicMeterCommand(currentState?.current_command)
    ? normalizeRawCaptureConfig(currentState.current_command.raw_capture)
    : null;
  const micConfig = isMicMeterCommand(currentState?.current_command)
    ? currentState.current_command.mic_config
    : null;
  const rawCaptureConfigKey = rawCaptureConfig
    ? `${String(currentState?.current_command?.command_id || rawCaptureConfig.capture_id)}:${rawCaptureConfig.capture_id}:${rawCaptureConfig.label}:${rawCaptureConfig.target_sample_count}:${micConfig?.audio_source || "default"}`
    : `disabled:${micConfig?.audio_source || "default"}`;

  return (
    <SafeAreaView style={styles.safeArea}>
      <StatusBar barStyle="light-content" />
      <ScrollView contentContainerStyle={styles.container} keyboardShouldPersistTaps="handled">
        <View style={styles.hero}>
          <Text style={styles.kicker}>PHONE NOISE SOURCE</Text>
          <Text style={styles.title}>Remote tone source for the Mac benchmark</Text>
          <Text style={styles.subtitle}>
            Keep this app on the phone. The Mac tells it when to play a tone, then records the mic and saves the run artifacts.
          </Text>
        </View>

        <View style={styles.card}>
          <Text style={styles.cardLabel}>Mac server URL</Text>
          <TextInput
            value={serverInput}
            onChangeText={setServerInput}
            autoCapitalize="none"
            autoCorrect={false}
            placeholder="http://127.0.0.1:8765"
            placeholderTextColor="#6b7d75"
            style={styles.input}
          />
          <View style={styles.row}>
            <Pressable
              onPress={() => {
                lastSeenRevisionRef.current = -1;
                const nextUrl = normalizeUrl(serverInput);
                setServerUrl(nextUrl);
              }}
              style={({ pressed }) => [styles.button, pressed && styles.buttonPressed]}
            >
              <Text style={styles.buttonText}>Connect</Text>
            </Pressable>
            <Pressable
              onPress={() => {
                void primeAudio(false).catch(() => {});
              }}
              style={({ pressed }) => [styles.secondaryButton, pressed && styles.buttonPressed]}
            >
              <Text style={styles.secondaryButtonText}>{audioPrimed ? "Audio primed" : "Prime audio"}</Text>
            </Pressable>
          </View>
          <Text style={styles.statusText}>
            {connectionState === "connected" ? "Connected" : "Disconnected"} | {playing ? "Playing" : "Idle"}
          </Text>
          <Text style={styles.detailText}>{connectionDetail}</Text>
          {lastError ? <Text style={styles.errorText}>{lastError}</Text> : null}
          <Pressable
            onPress={() => setMicMeterEnabled((current) => !current)}
            style={({ pressed }) => [styles.secondaryButton, pressed && styles.buttonPressed, styles.micToggleButton]}
          >
            <Text style={styles.secondaryButtonText}>
              {micMeterEnabled ? "Disable mic meter" : "Enable mic meter"}
            </Text>
          </Pressable>
          <Text style={styles.detailText}>
            {micMeterEnabled ? "Mic meter is on. The phone mic telemetry is live below." : "Mic meter stays off until you enable it for diagnostics."}
          </Text>
        </View>

        <View style={styles.card}>
          <Text style={styles.cardLabel}>Current command</Text>
          {stateSummary ? (
            <>
              <Text style={styles.commandTitle}>{stateSummary.kind}</Text>
              <Text style={styles.commandLine}>Command id: {stateSummary.command_id}</Text>
              {isPlayToneCommand(stateSummary) ? (
                <>
                  <Text style={styles.commandLine}>Tone: {Number(stateSummary.frequency_hz || 0).toFixed(1)} Hz</Text>
                  <Text style={styles.commandLine}>Amplitude: {Number(stateSummary.amplitude || 0).toFixed(2)}</Text>
                  <Text style={styles.commandLine}>Audio URL: {stateSummary.audio_url || "<none>"}</Text>
                </>
              ) : null}
              {isMediaVolumeCommand(stateSummary) ? (
                <>
                  <Text style={styles.commandLine}>Stream: {stateSummary.stream || "STREAM_MUSIC"}</Text>
                  <Text style={styles.commandLine}>Steps from min: {String(stateSummary.steps_from_min ?? 0)}</Text>
                  <Text style={styles.commandLine}>Settle: {String(stateSummary.settle_ms ?? 0)} ms</Text>
                </>
              ) : null}
              <Text style={styles.commandLine}>Last command change: {formatTimestamp(lastCommandChangeAt)}</Text>
            </>
          ) : (
            <Text style={styles.detailText}>Waiting for the first command from the Mac.</Text>
          )}
        </View>

        <View style={styles.card}>
          <View style={styles.rowBetween}>
            <Text style={styles.cardLabel}>Phone state</Text>
            {connectionState === "connected" ? <ActivityIndicator color="#f4a261" /> : null}
          </View>
          <Text style={styles.commandLine}>Revision: {String(currentState?.revision ?? 0)}</Text>
          <Text style={styles.commandLine}>Command count: {String(currentState?.command_count ?? 0)}</Text>
          <Text style={styles.commandLine}>Last sync: {formatTimestamp(lastStateRefreshAt)}</Text>
          <Text style={styles.commandLine}>Server base URL: {String(currentState?.base_url || serverUrl)}</Text>
          <Text style={styles.commandLine}>Command log file: {String(currentState?.command_log_file || "phone_command_log.jsonl")}</Text>
          <Text style={styles.commandLine}>
            Media volume: {mediaVolumeStatus.ok ? `${String(mediaVolumeStatus.final_volume ?? "<none>")} / ${String(mediaVolumeStatus.target_volume ?? "<none>")} (${mediaVolumeStatus.method || "unknown"})` : mediaVolumeStatus.detail}
          </Text>
          <Text style={styles.commandLine}>
            Mic meter: {micStatus.detail}
          </Text>
          {micMeterEnabled ? (
            <MicMeterPanel
              onStatus={setMicStatus}
              serverUrl={serverUrl}
              targetToneFrequencyHz={targetToneFrequencyHz}
              toneBankHz={micMeterToneBankHz(currentState?.current_command)}
              rawCaptureConfig={rawCaptureConfig}
              rawCaptureConfigKey={rawCaptureConfigKey}
              micConfig={micConfig}
            />
          ) : null}
        </View>
      </ScrollView>
    </SafeAreaView>
  );
}

const styles = StyleSheet.create({
  safeArea: {
    flex: 1,
    backgroundColor: "#09140f",
  },
  container: {
    padding: 20,
    gap: 16,
    backgroundColor: "#09140f",
  },
  hero: {
    paddingVertical: 12,
    gap: 8,
  },
  kicker: {
    color: "#7fa99b",
    fontSize: 12,
    letterSpacing: 2,
    fontWeight: "700",
  },
  title: {
    color: "#f4f1e8",
    fontSize: 34,
    lineHeight: 38,
    fontWeight: "800",
  },
  subtitle: {
    color: "#a7b8b0",
    fontSize: 16,
    lineHeight: 22,
  },
  card: {
    backgroundColor: "#102019",
    borderWidth: 1,
    borderColor: "#20362d",
    borderRadius: 20,
    padding: 16,
    gap: 10,
  },
  cardLabel: {
    color: "#f4a261",
    fontSize: 12,
    letterSpacing: 1.6,
    fontWeight: "700",
    textTransform: "uppercase",
  },
  input: {
    backgroundColor: "#f3eee2",
    color: "#102019",
    borderRadius: 14,
    paddingHorizontal: 14,
    paddingVertical: 12,
    fontSize: 15,
  },
  row: {
    flexDirection: "row",
    gap: 10,
  },
  rowBetween: {
    flexDirection: "row",
    alignItems: "center",
    justifyContent: "space-between",
  },
  button: {
    flex: 1,
    alignItems: "center",
    justifyContent: "center",
    backgroundColor: "#f4a261",
    borderRadius: 14,
    paddingVertical: 12,
  },
  secondaryButton: {
    flex: 1,
    alignItems: "center",
    justifyContent: "center",
    backgroundColor: "#1f3a30",
    borderRadius: 14,
    paddingVertical: 12,
    borderWidth: 1,
    borderColor: "#325346",
  },
  buttonPressed: {
    opacity: 0.8,
    transform: [{ scale: 0.99 }],
  },
  buttonText: {
    color: "#102019",
    fontSize: 15,
    fontWeight: "800",
  },
  secondaryButtonText: {
    color: "#f4f1e8",
    fontSize: 15,
    fontWeight: "700",
  },
  micToggleButton: {
    alignSelf: "flex-start",
  },
  micMeterPanel: {
    marginTop: 6,
    gap: 8,
  },
  statusText: {
    color: "#d2dfd9",
    fontSize: 14,
    fontWeight: "700",
  },
  detailText: {
    color: "#a7b8b0",
    fontSize: 14,
    lineHeight: 20,
  },
  errorText: {
    color: "#ff9f9f",
    fontSize: 13,
    lineHeight: 18,
  },
  commandTitle: {
    color: "#f4f1e8",
    fontSize: 20,
    fontWeight: "800",
  },
  commandLine: {
    color: "#d5e0db",
    fontSize: 14,
    lineHeight: 20,
  },
});
