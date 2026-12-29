// The phone half of the canceller, as a web page. It follows the same commands as the app in
// mobile/phone-noise-source and reports the same way: tone readings, raw recordings, a heartbeat.

import { lostSound, playedAtAnotherSpeed, toneBank } from "./bank.js";

const DECIMATION = 6;
const WINDOW_SEC = 0.4;
const REPORT_EVERY_MS = 80;
const STREAM_SAMPLES = 160; // 20 ms of the decimated sound, or more while the last block is on its way
const RAW = { echoCancellation: false, noiseSuppression: false, autoGainControl: false, voiceIsolation: false, channelCount: 1 };

const show = (id, words) => {
  document.getElementById(id).textContent = words;
};

const mic = { context: null, rate: 48000, clock: "", total: 0, offset: 0, samples: [], reported: 0, level: null };
// Where sound was lost: no reading is sent of a window that holds any of it, the stream jumps one number, so that
// whoever records from it starts over, and the heartbeat counts the stretches.
const damage = { find: lostSound(), now: false, until: 0, count: 0, why: "", at: 0, fastSince: null };
const FAST_AT_MOST_SEC = 5; // longer than this and it is the noise's own pitch, not Safari catching up
let tones = [];
let capture = null;
let settings = {};
let commandId = "";
let revision = -1;

async function post(path, body) {
  try {
    const response = await fetch(path, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(body),
    });
    return response.ok ? await response.json() : null;
  } catch {
    return null; // the next one comes in a moment
  }
}

// Every sample, averaged down, goes to the Mac as it comes.
const flow = { rest: [], pending: [], next: 0, sending: false, clock: "" };

function streamOn(frames) {
  if (flow.clock !== mic.clock) Object.assign(flow, { clock: mic.clock, rest: [], pending: [], next: 0 });
  for (const value of frames) {
    flow.rest.push(value);
    if (flow.rest.length === DECIMATION) {
      flow.pending.push(flow.rest.reduce((sum, x) => sum + x, 0) / DECIMATION);
      flow.rest = [];
    }
  }
  if (flow.sending || flow.pending.length < STREAM_SAMPLES) return;
  const block = Float32Array.from(flow.pending);
  const address = `/api/stream?clock=${flow.clock}&rate=${mic.rate / DECIMATION}&start=${flow.next}`;
  flow.next += block.length;
  flow.pending = [];
  flow.sending = true;
  fetch(address, { method: "POST", body: block })
    .catch(() => null) // a lost block shows as a jump in the numbers
    .finally(() => (flow.sending = false));
}

function spoil(why) {
  if (!damage.now) Object.assign(damage, { count: damage.count + 1, why, at: Date.now() });
  flow.next += damage.now ? 0 : 1;
  damage.now = true;
  damage.until = mic.total;
  show("damage", `${damage.count} damaged ${damage.count === 1 ? "stretch" : "stretches"}, the last: ${why}`);
}

function hear(frames) {
  const lost = damage.find(frames);
  streamOn(frames);
  const analysisRate = mic.rate / DECIMATION;
  let index = mic.offset;
  for (; index < frames.length; index += DECIMATION) {
    mic.samples.push(frames[index]);
    mic.total += 1;
  }
  mic.offset = index - frames.length;
  const fast = otherSpeed(analysisRate);
  if (lost) spoil("silence where sound should be");
  else if (fast) spoil("played at another speed to catch up");
  else damage.now = false;
  const keep = Math.ceil(analysisRate);
  if (mic.samples.length > keep) mic.samples.splice(0, mic.samples.length - keep);
  let energy = 0;
  let peak = 0;
  for (const value of frames) {
    energy += value * value;
    peak = Math.max(peak, Math.abs(value));
  }
  mic.level = { rms: Math.sqrt(energy / frames.length), peak };
  sendReading(analysisRate);
  if (capture) record(frames);
}

function otherSpeed(analysisRate) {
  const fast = tones.some((hz) => playedAtAnotherSpeed(mic.samples, analysisRate, hz));
  damage.fastSince = fast ? (damage.fastSince ?? mic.total) : null;
  return fast && mic.total - damage.fastSince < FAST_AT_MOST_SEC * analysisRate;
}

function sendReading(analysisRate) {
  const size = Math.floor(analysisRate * WINDOW_SEC);
  if (!tones.length || mic.samples.length < size || performance.now() - mic.reported <= REPORT_EVERY_MS) return;
  mic.reported = performance.now();
  const start = mic.total - size;
  if (start < damage.until) return;
  void post("/api/tone-bank", {
    sample_clock_id: mic.clock,
    window_start_sample: start,
    window_sample_rate_hz: analysisRate,
    window_sec: size / analysisRate,
    tones: toneBank(mic.samples.slice(-size), analysisRate, tones, start),
    updated_at_ms: Date.now(),
  });
}

function record(frames) {
  const room = capture.wanted - capture.filled;
  const part = frames.subarray(0, Math.min(room, frames.length));
  capture.data.set(part, capture.filled);
  capture.filled += part.length;
  if (capture.filled >= capture.wanted) {
    const { capture_id, label, data } = capture;
    capture = null;
    void post("/api/phone-raw-audio", { capture_id, label, sample_rate: mic.rate, samples: Array.from(data) });
  }
}

function obey(command) {
  if (!command || command.command_id === commandId) return;
  commandId = command.command_id;
  if (command.kind !== "enable_mic_meter") return;
  tones = command.target_tone_frequencies_hz || [];
  show("tones", tones.length ? tones.map((hz) => `${hz.toFixed(1)} Hz`).join(", ") : "nothing yet");
  const wanted = command.raw_capture;
  if (wanted) {
    const count = Math.round(wanted.target_duration_sec * mic.rate);
    capture = {
      capture_id: wanted.capture_id,
      label: wanted.label,
      wanted: count,
      filled: 0,
      data: new Float32Array(count),
    };
  }
}

function follow() {
  const stream = new EventSource("/api/state-stream");
  stream.addEventListener("snapshot", (event) => {
    const state = JSON.parse(event.data);
    revision = state.revision;
    show("link", "connected");
    obey(state.current_command);
  });
  stream.onerror = () => show("link", "lost, trying again");
}

function heartbeat() {
  const running = mic.context?.state === "running";
  const decibels = (value) => 20 * Math.log10(Math.max(value, 1e-6));
  void post("/api/phone-heartbeat", {
    app_marker: "phone-web-page",
    screen: "phone-noise-source",
    connection_state: "connected",
    audio_primed: true,
    playing: false,
    server_url: location.origin,
    revision,
    current_command_kind: "enable_mic_meter",
    pcm_mic_runtime: { user_agent: navigator.userAgent, track_settings: settings },
    mic_meter: {
      ok: running && mic.level !== null,
      is_streaming: running,
      sample_rate: mic.rate,
      rms_dbfs: decibels(mic.level?.rms || 0),
      peak_dbfs: decibels(mic.level?.peak || 0),
      detail: running ? "web page microphone" : "stopped: tap Start again",
      damaged_count: damage.count,
      damaged_why: damage.why,
      damaged_at_ms: damage.at,
      updated_at_ms: Date.now(),
      freshness_ok: running,
    },
  });
}

async function open() {
  const stream = await navigator.mediaDevices.getUserMedia({ audio: RAW });
  const [track] = stream.getAudioTracks();
  settings = track.getSettings();
  // At the microphone's own rate, where the browser says it: Safari then has nothing to convert, and the rounding of
  // that conversion is what seems to fill its buffer until it has to catch up.
  const context = new AudioContext(settings.sampleRate ? { sampleRate: settings.sampleRate } : {});
  await context.audioWorklet.addModule("mic-worklet.js");
  const tap = new AudioWorkletNode(context, "tap");
  // A new clock id tells the Mac that angles from before and after cannot be compared.
  const restart = () => {
    Object.assign(mic, { clock: `web-${Date.now()}`, total: 0, offset: 0, samples: [] });
    damage.until = 0; // counted on the old clock
  };
  restart();
  context.onstatechange = () => context.state === "running" || restart();
  // Safari takes the microphone away for a moment on a call, an alert or a change of route.
  track.onmute = () => spoil("the phone muted the microphone");
  tap.port.onmessage = (event) => hear(event.data);
  context.createMediaStreamSource(stream).connect(tap);
  tap.connect(context.destination); // silent: the worklet writes nothing, but it must be pulled
  await context.resume();
  Object.assign(mic, { context, rate: context.sampleRate });
  show("mic", `on, ${context.sampleRate} Hz, ${track.label}`);
  const on = ["echoCancellation", "noiseSuppression", "autoGainControl", "voiceIsolation"].filter((name) => settings[name]);
  const unsaid = ["echoCancellation", "noiseSuppression", "autoGainControl"].filter((name) => !(name in settings));
  show("processing", (on.length ? `still on: ${on.join(", ")}` : "off, as far as the browser says")
    + (unsaid.length ? ` (it does not say for ${unsaid.join(", ")})` : ""));
  await stayAwake();
  // The phone drops the lock whenever the page is left, so it is asked for again on the way back.
  document.addEventListener("visibilitychange", () => document.visibilityState === "visible" && stayAwake());
}

async function stayAwake() {
  try {
    await navigator.wakeLock.request("screen");
  } catch {
    show("problem", "Keep your screen on.");
  }
}

// The marker has to stay where it is on the phone when the phone is turned on its side. Chrome on Android can
// lock a page to portrait, in full screen only. iPhones cannot, so the content is turned back there.
async function lockUpright() {
  try {
    if (!document.fullscreenElement) await document.documentElement.requestFullscreen();
    await screen.orientation.lock("portrait");
  } catch {
    // no full screen or no lock here: holdUpright turns the content back
  }
}

function holdUpright() {
  const angle = ((window.orientation ?? screen.orientation?.angle ?? 0) + 360) % 360;
  if (angle === 90 || angle === 270) document.documentElement.dataset.turned = angle;
  else delete document.documentElement.dataset.turned;
}

addEventListener("resize", holdUpright);
addEventListener("orientationchange", holdUpright);
holdUpright();

document.getElementById("start").addEventListener("click", async (event) => {
  event.target.disabled = true;
  lockUpright(); // first: full screen is only given right after a tap
  // Leaving full screen drops the lock; the next tap anywhere takes it again.
  document.addEventListener("click", lockUpright);
  try {
    await open();
    follow();
    setInterval(heartbeat, 1000);
    event.target.textContent = "Microphone on";
    show("step", "All set. Keep this page open and look at your Mac.");
  } catch (error) {
    show("problem", `The microphone didn't start. Allow it and try again. (${error.message || error})`);
    event.target.disabled = false;
  }
});
