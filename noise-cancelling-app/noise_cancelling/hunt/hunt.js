// The phone half of the hum hunter: sends what the microphone hears to the Mac and shows what the Mac makes of it.

const RAW = { echoCancellation: false, noiseSuppression: false, autoGainControl: false, voiceIsolation: false, channelCount: 1 };
const BAR = { from: -100, to: -20 }; // dB of full scale
const SAME_HZ = 3;

const $ = (id) => document.getElementById(id);
const flow = { clock: "", rate: 48000, pending: [], length: 0, next: 0, sending: false };
let best = []; // the loudest each pitch has been

async function send() {
  if (flow.sending || flow.length < flow.rate / 3) return;
  const block = new Float32Array(flow.length);
  let at = 0;
  for (const part of flow.pending) {
    block.set(part, at);
    at += part.length;
  }
  const address = `/audio?clock=${flow.clock}&rate=${flow.rate}&start=${flow.next}`;
  Object.assign(flow, { pending: [], length: 0, next: flow.next + block.length, sending: true });
  await ask(address, block);
  flow.sending = false;
}

async function ask(address, body) {
  try {
    const response = await fetch(address, { method: "POST", body });
    if (!response.ok) throw new Error(response.status === 403 ? "Scan the Mac's code again." : response.statusText);
    show(await response.json());
    $("problem").textContent = "";
  } catch (error) {
    $("problem").textContent = `No answer from the Mac. ${error.message}`;
  }
}

const element = (tag, words = "", kind = "") => Object.assign(document.createElement(tag), { textContent: words, className: kind });
const along = (db) => `${Math.max(0, Math.min(100, (100 * (db - BAR.from)) / (BAR.to - BAR.from)))}%`;

function bar(tone) {
  let peak = best.find((b) => Math.abs(b.hz - tone.hz) < SAME_HZ);
  if (!peak) best.push((peak = { hz: tone.hz, db: tone.db }));
  peak.db = Math.max(peak.db, tone.db);
  const row = element("div", "", tone.reachable ? "tone" : "tone out");
  const title = element("div");
  title.append(element("b", `${Math.round(tone.hz)} Hz `), element("small", `${Math.round(tone.db)} dB${tone.reachable ? "" : " · outside what we can cancel"}`));
  const track = element("div", "", "track");
  const fill = element("div", "", "fill");
  const mark = element("div", "", "best");
  fill.style.width = along(tone.db);
  mark.style.left = along(peak.db);
  track.append(fill, mark);
  row.append(title, track);
  return row;
}

function show(state) {
  $("verdict").textContent = state.verdict.words;
  $("verdict").className = state.verdict.level;
  $("tones").replaceChildren(...(state.tones.length ? state.tones.map(bar) : [element("p", "No hum heard right now.")]));
  const recording = state.recording;
  $("recording").textContent = recording ? `● Recording “${recording.name}”, ${recording.left} s left. Hold still and stay quiet.` : "";
  $("save").disabled = !!recording;
  $("said").textContent = state.said;
  const words = { clearly: "worth trying, clearly quieter", partly: "worth trying", try: "worth trying, fainter hum", maybe: "maybe", no: "nothing to gain", talk: "spoiled by talk or noise, save it again", waiting: "?" };
  // Only when something changed: a button replaced under a finger loses the tap.
  const listed = JSON.stringify([state.spots, making, !!recording]);
  if (listed === shownSpots) return;
  shownSpots = listed;
  $("spots").replaceChildren(...state.spots.map((s) => spot(s, `${s.name}: ${words[s.level]}`, recording)));
}

let shownSpots = "";

function spot(saved, words, recording) {
  const row = element("li", words);
  const hear = element("button", saved.id === making ? "Simulating…" : "Hear before/after");
  hear.disabled = !!making || !!recording;
  hear.addEventListener("click", () => preview(saved));
  row.append(hear);
  return row;
}

// Both clips play in step, over and over, and the buttons choose which one is heard.
let player; // the phone's sound output, the same context that listens
let playing = []; // one { source, gain } for before and one for after
let making = ""; // the spot being simulated

async function preview(saved) {
  stop();
  making = saved.id;
  $("preview").hidden = false;
  $("words").textContent = `Simulating “${saved.name}”… this takes a few seconds.`;
  try {
    const response = await fetch("/preview", { method: "POST", body: JSON.stringify({ spot: saved.id }) });
    if (!response.ok) throw new Error(response.statusText);
    const made = await response.json();
    playing = [made.before, made.after].map((clip) => loop(clip, made.rate));
    const at = player.currentTime + 0.05;
    playing.forEach(({ source }) => source.start(at));
    choose(0);
    $("words").textContent = `${saved.name}. ${made.words}`;
  } catch (error) {
    $("words").textContent = `No preview. ${error.message}`;
  }
  making = "";
}

function loop(packed, rate) {
  const bytes = Uint8Array.from(atob(packed), (c) => c.charCodeAt(0));
  const samples = Float32Array.from(new Int16Array(bytes.buffer), (v) => v / 32767);
  const fade = Math.round(rate / 50); // no click where the clip starts over
  for (let i = 0; i < fade; i++) {
    samples[i] *= i / fade;
    samples[samples.length - 1 - i] *= i / fade;
  }
  const buffer = player.createBuffer(1, samples.length, rate);
  buffer.copyToChannel(samples, 0);
  const source = new AudioBufferSourceNode(player, { buffer, loop: true });
  const gain = new GainNode(player, { gain: 0 });
  source.connect(gain).connect(player.destination);
  return { source, gain };
}

function choose(which) {
  playing.forEach(({ gain }, i) => gain.gain.setTargetAtTime(i === which ? 1 : 0, player.currentTime, 0.02));
  ["before", "after"].forEach((id, i) => $(id).classList.toggle("on", playing.length > 0 && i === which));
}

function stop() {
  playing.forEach(({ source }) => source.stop());
  playing = [];
  choose(-1);
}

async function open() {
  const stream = await navigator.mediaDevices.getUserMedia({ audio: RAW });
  const settings = stream.getAudioTracks()[0].getSettings();
  const context = (player = new AudioContext());
  await context.audioWorklet.addModule("mic-worklet.js");
  const tap = new AudioWorkletNode(context, "tap");
  // A new clock id tells the Mac that the sound before and after do not join.
  const restart = () => Object.assign(flow, { clock: `hunt-${Date.now()}`, rate: context.sampleRate, pending: [], length: 0, next: 0 });
  restart();
  context.onstatechange = () => context.state === "running" || restart();
  tap.port.onmessage = (event) => {
    flow.pending.push(event.data);
    flow.length += event.data.length;
    if (flow.length > flow.rate * 5) restart(); // the Mac has been away: start afresh
    void send();
  };
  context.createMediaStreamSource(stream).connect(tap);
  tap.connect(context.destination); // silent: the worklet writes nothing, but it must be pulled
  await context.resume();
  const on = ["echoCancellation", "noiseSuppression", "autoGainControl", "voiceIsolation"].filter((name) => settings[name]);
  if (on.length) $("problem").textContent = `The phone still has ${on.join(", ")} on: the levels can't be trusted.`;
  $("processing").textContent = on.length ? "" : "The phone's noise reduction and level control are off, as far as the browser says.";
  await stayAwake();
  document.addEventListener("visibilitychange", () => document.visibilityState === "visible" && context.resume().then(stayAwake));
}

async function stayAwake() {
  try {
    await navigator.wakeLock.request("screen");
  } catch {
    $("problem").textContent = "Keep your screen on.";
  }
}

$("start").addEventListener("click", async () => {
  $("start").disabled = true;
  try {
    await open();
    $("start").hidden = true;
    $("live").hidden = false;
  } catch (error) {
    $("problem").textContent = `The microphone didn't start. Allow it and try again. (${error.message || error})`;
    $("start").disabled = false;
  }
});
$("save").addEventListener("click", () => {
  stop(); // the recording must not hear the preview
  void ask("/save", JSON.stringify({ name: $("name").value }));
});
$("before").addEventListener("click", () => choose(0));
$("after").addEventListener("click", () => choose(1));
$("stop").addEventListener("click", stop);
$("reset").addEventListener("click", (event) => {
  event.preventDefault();
  best = [];
});
