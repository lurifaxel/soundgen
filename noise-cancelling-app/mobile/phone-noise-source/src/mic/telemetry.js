// How often each measurement is redone, and what is sent along with it.

import { computeStability, estimateLowFrequencyTelemetry, estimateToneTelemetry } from "./estimates";
import { referencePhaseDeg, toneBank } from "./tone_clock";

const SLOW_UPDATE_MS = 500;
// Cancellation readings: short and sent as soon as computed, so the Mac reacts quickly.
const TONE_BANK_WINDOW_SEC = 0.4;
const TONE_BANK_UPDATE_MS = 80;

export function updateLowFrequency(session, analysisRate) {
  const previous = session.status.low_frequency_telemetry || null;
  const { lowFrequency, samples } = session;
  if (samples.length < analysisRate * 0.5 || Date.now() - lowFrequency.lastUpdateMs <= SLOW_UPDATE_MS) {
    return previous;
  }
  lowFrequency.lastUpdateMs = Date.now();
  const estimate = estimateLowFrequencyTelemetry(samples, analysisRate);
  if (!estimate) {
    return previous;
  }
  remember(lowFrequency.history, estimate, 4);
  return { ...estimate, stability: computeStability(lowFrequency.history), updated_at_ms: Date.now() };
}

// The tones being cancelled. Sent straight to the Mac, without waiting for the heartbeat.
export function updateToneBank(session, analysisRate, { toneBankHz, serverUrl }) {
  const previous = session.status.tone_bank_telemetry || null;
  if (!toneBankHz.length) {
    return null;
  }
  const size = Math.floor(analysisRate * TONE_BANK_WINDOW_SEC);
  const tooSoon = Date.now() - session.toneBank.lastUpdateMs <= TONE_BANK_UPDATE_MS;
  if (session.samples.length < size || tooSoon) {
    return previous;
  }
  session.toneBank.lastUpdateMs = Date.now();
  const windowStartSample = session.clock.total - size;
  const telemetry = {
    sample_clock_id: session.clock.id,
    window_start_sample: windowStartSample,
    window_sample_rate_hz: analysisRate,
    window_sec: size / analysisRate,
    tones: toneBank(session.samples.slice(-size), analysisRate, toneBankHz, windowStartSample),
    updated_at_ms: Date.now(),
  };
  void fetch(`${String(serverUrl).trim().replace(/\/+$/, "")}/api/tone-bank`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(telemetry),
  }).catch(() => {});
  return telemetry;
}

export function updateTargetTone(session, analysisRate, targetHz) {
  if (!Number.isFinite(targetHz) || targetHz <= 0) {
    return null;
  }
  const previous = session.status.target_tone_telemetry || null;
  const { targetTone, samples, clock } = session;
  if (Date.now() - targetTone.lastUpdateMs <= SLOW_UPDATE_MS) {
    return previous;
  }
  targetTone.lastUpdateMs = Date.now();
  const estimate = estimateToneTelemetry(samples, analysisRate, targetHz);
  if (!estimate) {
    return previous;
  }
  remember(targetTone.history, estimate, 6);
  const windowStartSample = clock.total - samples.length;
  return {
    ...estimate,
    sample_clock_id: clock.id,
    window_start_sample: windowStartSample,
    window_sample_rate_hz: analysisRate,
    reference_phase_deg: referencePhaseDeg(estimate.phase_deg, targetHz, windowStartSample, analysisRate),
    stability: computeStability(targetTone.history),
    updated_at_ms: Date.now(),
  };
}

function remember(history, { frequency_hz, magnitude_dbfs, confidence_db }, limit) {
  history.push({ frequency_hz, magnitude_dbfs, confidence_db });
  while (history.length > limit) {
    history.shift();
  }
}
