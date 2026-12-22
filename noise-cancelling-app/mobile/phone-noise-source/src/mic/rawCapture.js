// Record untouched samples when the Mac asks, and upload them.

export function emptyCapture() {
  return {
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
}

// Start a recording for this config, or clear the last one if there is none.
export function armCapture(session, config, publish) {
  if (!config) {
    console.log("[raw-capture] disabled");
    session.rawCapture = emptyCapture();
    return;
  }
  console.log(
    `[raw-capture] armed ${config.capture_id} (${config.label}) ${config.target_sample_count} samples @ ${config.sample_rate} Hz`,
  );
  session.rawCapture = {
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
  publish({
    ...session.status,
    raw_audio_capture: {
      ...describe(session.rawCapture),
      artifact: null,
      wav_path: null,
      metadata_path: null,
      upload_after_ms: undefined,
      uploaded: false,
      uploading: false,
      upload_error: null,
      armed: true,
    },
  });
}

export function appendToCapture(session, frames, { serverUrl, publish }) {
  const capture = session.rawCapture;
  if (!capture.capture_id || capture.uploaded) {
    return;
  }
  const upload = () => void uploadCapture(session, capture, { serverUrl, publish });
  if (!capture.first_buffer_logged && frames.length > 0) {
    capture.first_buffer_logged = true;
    console.log(`[raw-capture] first buffer ${capture.capture_id} (${frames.length} frames)`);
  }
  const target = Math.max(1, capture.target_sample_count || 0);
  const remaining = target - capture.samples.length;
  if (remaining > 0) {
    capture.samples.push(...Array.from(frames.slice(0, Math.min(frames.length, remaining))));
    if (capture.samples.length >= target && !capture.uploading) {
      upload();
    }
  }
  if (overdue(capture)) {
    upload();
  }
}

export async function uploadCapture(session, capture, { serverUrl, publish, force = false }) {
  if (!hasSomethingToSend(capture) || (!force && capture.samples.length < capture.target_sample_count)) {
    return;
  }
  const count = `${capture.samples.length}/${capture.target_sample_count}`;
  console.log(`[raw-capture] upload start ${capture.capture_id} (${count})`);
  console.log(`[raw-capture] uploading ${capture.capture_id} (${count})`);
  capture.uploading = true;
  capture.error = null;
  const report = (details) =>
    publish({ ...session.status, raw_audio_capture: { ...describe(capture), ...details } });
  report({ ok: false, completed_at_ms: null, uploaded: false, uploading: true, upload_error: null });
  try {
    const saved = await send(serverUrl, capture);
    capture.uploaded = true;
    capture.completed_at_ms = Date.now();
    capture.error = null;
    capture.artifact = saved?.artifact || null;
    capture.wav_path = saved?.wav_path || null;
    capture.metadata_path = saved?.metadata_path || null;
    console.log(`[raw-capture] upload ok ${capture.capture_id}`);
    const { artifact, wav_path, metadata_path } = capture;
    report({ ok: true, uploaded: true, upload_error: null, artifact, wav_path, metadata_path });
  } catch (error) {
    capture.error = String(error?.message || error);
    console.error(`[raw-capture] upload failed for ${capture.capture_id}: ${capture.error}`);
    report({ ok: false, completed_at_ms: null, uploaded: false, upload_error: capture.error });
  } finally {
    capture.uploading = false;
  }
}

// The recording as it appears in the status, or null when none was asked for.
export function captureStatus({ rawCapture }) {
  if (!rawCapture.capture_id) {
    return null;
  }
  return {
    ...describe(rawCapture),
    ok: Boolean(rawCapture.uploaded) && !rawCapture.error,
    artifact: rawCapture.artifact,
    wav_path: rawCapture.wav_path,
    metadata_path: rawCapture.metadata_path,
    uploading: rawCapture.uploading,
    uploaded: rawCapture.uploaded,
    error: rawCapture.error,
    armed: !rawCapture.uploaded && !rawCapture.error,
  };
}

function describe(capture) {
  return {
    ok: false,
    capture_id: capture.capture_id,
    label: capture.label,
    sample_rate: capture.sample_rate,
    sample_count: capture.samples.length,
    target_sample_count: capture.target_sample_count,
    upload_after_ms: capture.upload_after_ms,
    started_at_ms: capture.started_at_ms,
    completed_at_ms: capture.completed_at_ms,
  };
}

function hasSomethingToSend(capture) {
  return Boolean(capture && !capture.uploaded && !capture.uploading && capture.capture_id && capture.samples.length);
}

// Time is up: send what there is, even if short.
function overdue(capture) {
  const after = Number(capture.upload_after_ms || 0);
  return !capture.uploading && capture.samples.length > 0 && after > 0 && Date.now() >= after;
}

async function send(serverUrl, { capture_id, label, sample_rate, samples }) {
  const response = await fetch(`${serverUrl}/api/phone-raw-audio`, {
    method: "POST",
    headers: { Accept: "application/json", "Content-Type": "application/json" },
    body: JSON.stringify({ capture_id, label, sample_rate, samples }),
  });
  if (!response.ok) {
    throw new Error(`HTTP ${response.status}`);
  }
  return (await response.json())?.capture;
}
