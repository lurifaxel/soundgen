// Tell the Mac what the phone is doing. The testbed setup checks this.

import { PCM_MIC_JS_MARKER } from "../mic/pcm_mic_source";
import { isMicMeterFresh } from "../mic/statuses";

const APP_RUNTIME_MARKER = "phone-noise-source-pcm-lifecycle-2026-06-17_15-43";

export async function sendHeartbeat(url, state, report) {
  try {
    await fetch(`${url}/api/phone-heartbeat`, {
      method: "POST",
      headers: { Accept: "application/json", "Content-Type": "application/json" },
      body: JSON.stringify(heartbeatBody(url, state, report)),
    });
  } catch {
    // Heartbeat is best-effort; the main state poll still drives the UI.
  }
}

function heartbeatBody(url, state, { micStatus, mediaVolume, pcmRuntime, audioPrimed, playing }) {
  return {
    app_marker: APP_RUNTIME_MARKER,
    pcm_mic_js_marker: PCM_MIC_JS_MARKER,
    pcm_mic_native_marker: pcmRuntime?.native_marker || null,
    pcm_mic_runtime: pcmRuntime,
    screen: "phone-noise-source",
    connection_state: "connected",
    audio_primed: audioPrimed,
    playing,
    server_url: url,
    revision: Number(state?.revision ?? -1),
    current_command_kind: state?.current_command?.kind || "unknown",
    mic_meter: micMeterReport(micStatus || {}),
    media_volume: mediaVolume,
  };
}

function micMeterReport(status) {
  const report = {
    ...status,
    ok: Boolean(status.ok),
    is_streaming: typeof status.is_streaming === "boolean" ? status.is_streaming : Boolean(status.ok),
  };
  for (const key of ["low_frequency_estimate", "low_frequency_telemetry", "raw_audio_capture",
    "active_mic_config", "audio_effects"]) {
    report[key] = status[key] || null;
  }
  report.freshness_ok = isMicMeterFresh(status);
  return report;
}
