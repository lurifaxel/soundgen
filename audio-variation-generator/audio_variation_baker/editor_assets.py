EDITOR_HEAD = """
<style>
  #source-url-box, #source-url-box *, .source-url-bridge, #source-playback { display: none !important; }
  #editor-state-box, #editor-state-box *, .editor-state-bridge { display: none !important; }
  .download-bridge { display: none !important; }
  .sound-editor-shell {
    border: 1px solid #d9dee7;
    border-radius: 12px;
    padding: 16px;
    background: #ffffff;
    color: #20242b;
  }
  .sound-editor-title { font-size: 16px; font-weight: 650; margin-bottom: 8px; }
  .sound-editor-status, .sound-editor-help { color: #687181; font-size: 13px; }
  .sound-editor-status { margin-bottom: 12px; }
  .sound-editor-canvas {
    width: 100%;
    height: 180px;
    display: block;
    border: 1px solid #ffd1a3;
    border-radius: 8px;
    background: #fffaf5;
    cursor: ew-resize;
    touch-action: none;
  }
  .sound-editor-help { margin-top: 10px; line-height: 1.45; }
  .sound-editor-speed { display: grid; grid-template-columns: 70px 1fr 48px; gap: 10px; align-items: center; margin-top: 12px; color: #687181; font-size: 13px; }
  .sound-editor-speed input { width: 100%; accent-color: #ff7a00; }
  .sound-editor-toolbar { display: flex; justify-content: flex-end; gap: 6px; margin-bottom: 8px; }
  .sound-editor-toolbar button { border: 1px solid #d9dee7; border-radius: 6px; background: #fff; color: #4f78b8; cursor: pointer; font-size: 18px; line-height: 1; padding: 5px 9px; }
  .sound-editor-toolbar button:hover { background: #f1f5fb; }
  .sound-editor-player { display: grid; grid-template-columns: auto 1fr auto; gap: 10px; align-items: center; margin-bottom: 14px; padding: 9px 12px; border-radius: 6px; background: #444; color: #fff; }
  .sound-editor-player button { border: 0; background: transparent; color: #fff; cursor: pointer; font-size: 18px; padding: 0; }
  .sound-editor-player input { width: 100%; accent-color: #ff7a00; }
  .sound-editor-player-time { min-width: 82px; text-align: right; font-variant-numeric: tabular-nums; font-size: 13px; }
</style>
<script>
(() => {
  window.addEventListener("message", (event) => {
    if (event.data && event.data.type === "sound-editor-state") {
      window.__soundEditorState = event.data.state;
    }
  });
  const state = {
    trim_start: 0,
    trim_end: 0,
    volume_start: 1,
    volume_end: 1,
    volume_points: [],
    speed: 1,
    duration: 0,
    peaks: [],
    drag: null,
    loadToken: 0,
    playbackContext: null,
    playbackGain: null,
    playbackSource: null,
  };
  const byId = (id) => document.getElementById(id);
  const clamp = (value, min, max) => Math.min(max, Math.max(min, value));
  const canvas = () => byId("sound-editor-canvas");

  function documents() {
    const result = [document];
    try {
      if (window.parent && window.parent.document && window.parent.document !== document) result.push(window.parent.document);
    } catch (_) {}
    return result;
  }

  function findInDocuments(selector) {
    for (const root of documents()) {
      const element = root.querySelector(selector);
      if (element) return element;
    }
    return null;
  }

  function postState() {
    const statePayload = {
      trim_start: state.trim_start,
      trim_end: state.trim_end,
      volume_start: state.volume_start,
      volume_end: state.volume_end,
      volume_points: state.volume_points,
      speed: state.speed,
    };
    window.__soundEditorState = statePayload;
    try { window.parent.postMessage({ type: "sound-editor-state", state: statePayload }, "*"); } catch (_) {}
  }

  function sourceUrl() {
    const input = findInDocuments("#source-url-box input, #source-url-box textarea");
    const value = input ? input.value.trim() : "";
    if (value) {
      if (value.startsWith("/gradio_api/file=") || value.startsWith("http://") || value.startsWith("https://")) return value;
      if (value.startsWith("/")) return `/gradio_api/file=${encodeURI(value)}`;
      return value;
    }
    const players = documents().flatMap((root) => [...root.querySelectorAll("audio")]);
    const playback = players.find((element) => element.id !== "sound-editor-audio" && element.currentSrc && element.duration > 0);
    return playback ? playback.currentSrc : "";
  }

  function setStatus(message) {
    const element = byId("sound-editor-status");
    if (element) element.textContent = message;
  }

  function xForTime(time, width) {
    return state.duration ? (time / state.duration) * width : 0;
  }

  function timeForX(x, width) {
    return state.duration ? clamp(x / width, 0, 1) * state.duration : 0;
  }

  function yForVolume(volume, height) {
    const top = 22;
    const bottom = height - 34;
    return bottom - (clamp(volume, 0, 2) / 2) * (bottom - top);
  }

  function volumeForY(y, height) {
    const top = 22;
    const bottom = height - 34;
    return clamp(((bottom - y) / (bottom - top)) * 2, 0, 2);
  }

  function resizeCanvas() {
    const element = canvas();
    if (!element) return null;
    const ratio = window.devicePixelRatio || 1;
    const width = Math.max(1, element.clientWidth);
    const height = Math.max(1, element.clientHeight);
    element.width = Math.round(width * ratio);
    element.height = Math.round(height * ratio);
    const context = element.getContext("2d");
    context.setTransform(ratio, 0, 0, ratio, 0, 0);
    return { context, width, height };
  }

  function draw() {
    const sized = resizeCanvas();
    if (!sized) return;
    const { context, width, height } = sized;
    context.clearRect(0, 0, width, height);
    context.fillStyle = "#fffaf5";
    context.fillRect(0, 0, width, height);
    if (!state.duration) return;

    const startX = xForTime(state.trim_start, width);
    const endX = xForTime(state.trim_end, width);
    context.fillStyle = "rgba(255, 122, 0, 0.10)";
    context.fillRect(startX, 0, Math.max(0, endX - startX), height);
    context.fillStyle = "rgba(80, 90, 110, 0.10)";
    context.fillRect(0, 0, startX, height);
    context.fillRect(endX, 0, Math.max(0, width - endX), height);

    const center = (height - 34) / 2 + 4;
    const amplitude = (height - 62) / 2;
    context.strokeStyle = "#f08a24";
    context.lineWidth = 1;
    context.beginPath();
    state.peaks.forEach((peak, index) => {
      const x = (index / Math.max(1, state.peaks.length - 1)) * width;
      context.moveTo(x, center - peak * amplitude);
      context.lineTo(x, center + peak * amplitude);
    });
    context.stroke();

    context.setLineDash([5, 4]);
    context.strokeStyle = "#4f78b8";
    context.lineWidth = 2;
    context.beginPath();
    state.volume_points.forEach((point, index) => {
      const x = xForTime(point.time, width);
      const y = yForVolume(point.volume, height);
      if (index === 0) context.moveTo(x, y);
      else context.lineTo(x, y);
    });
    context.stroke();
    context.setLineDash([]);

    [startX, endX].forEach((x) => {
      context.strokeStyle = "#ff7a00";
      context.lineWidth = 3;
      context.beginPath();
      context.moveTo(x, 0);
      context.lineTo(x, height - 25);
      context.stroke();
    });

    state.volume_points.forEach((point) => {
      const x = xForTime(point.time, width);
      context.fillStyle = "#4f78b8";
      context.beginPath();
      context.arc(x, yForVolume(point.volume, height), 7, 0, Math.PI * 2);
      context.fill();
      context.strokeStyle = "#ffffff";
      context.lineWidth = 2;
      context.stroke();
    });

    context.fillStyle = "#687181";
    context.font = "12px system-ui, sans-serif";
    context.fillText(`${state.trim_start.toFixed(2)}s`, 8, height - 8);
    context.textAlign = "right";
    context.fillText(`${effectiveDuration().toFixed(2)}s`, width - 8, height - 8);
    context.textAlign = "left";
    postState();
    state.volume_points.forEach((point) => {
      const x = xForTime(point.time, width);
      context.textAlign = x > width - 80 ? "right" : "left";
      context.fillText(`${point.volume.toFixed(2)}x`, x + (x > width - 80 ? -8 : 8), yForVolume(point.volume, height) - 10);
    });
    context.textAlign = "left";
  }

  function renderSpeed() {
    const speed = byId("sound-editor-speed");
    const value = byId("sound-editor-speed-value");
    const duration = byId("sound-editor-duration");
    if (speed && value) value.textContent = `${Number(speed.value).toFixed(2)}x`;
    if (duration && state.duration) duration.textContent = `Edited length: ${((state.trim_end - state.trim_start) / state.speed).toFixed(2)}s`;
    renderPlayer();
  }

  function effectiveDuration() {
    return state.trim_end > state.trim_start ? (state.trim_end - state.trim_start) / state.speed : 0;
  }

  function formatTime(seconds) {
    const safe = Math.max(0, Number(seconds) || 0);
    if (safe < 60) return `${safe.toFixed(2)}s`;
    return `${Math.floor(safe / 60)}:${String(Math.floor(safe % 60)).padStart(2, "0")}`;
  }

  function volumeAtSourceTime(time) {
    if (!state.volume_points.length) return 1;
    if (time <= state.volume_points[0].time) return state.volume_points[0].volume;
    for (let index = 1; index < state.volume_points.length; index += 1) {
      const previous = state.volume_points[index - 1];
      const current = state.volume_points[index];
      if (time <= current.time) {
        const span = Math.max(0.000001, current.time - previous.time);
        const amount = (time - previous.time) / span;
        return previous.volume + (current.volume - previous.volume) * amount;
      }
    }
    return state.volume_points[state.volume_points.length - 1].volume;
  }

  function updatePlaybackVolume() {
    const audio = audioElement();
    const volume = volumeAtSourceTime(audio.currentTime);
    if (state.playbackGain) state.playbackGain.gain.value = volume;
    else audio.volume = clamp(volume, 0, 1);
  }

  function audioElement() {
    return byId("sound-editor-audio");
  }

  async function ensurePlaybackGraph() {
    if (!state.playbackContext) {
      state.playbackContext = new (window.AudioContext || window.webkitAudioContext)();
      state.playbackSource = state.playbackContext.createMediaElementSource(audioElement());
      state.playbackGain = state.playbackContext.createGain();
      state.playbackSource.connect(state.playbackGain).connect(state.playbackContext.destination);
    }
    if (state.playbackContext.state === "suspended") await state.playbackContext.resume();
    updatePlaybackVolume();
  }

  function renderPlayer() {
    const audio = byId("sound-editor-audio");
    const progress = byId("sound-editor-progress");
    const time = byId("sound-editor-player-time");
    if (!audio || !progress || !time) return;
    const total = effectiveDuration();
    const elapsed = state.speed ? Math.max(0, Math.min(total, (audio.currentTime - state.trim_start) / state.speed)) : 0;
    progress.max = String(Math.max(0.01, total));
    progress.value = String(elapsed);
    time.textContent = `${formatTime(elapsed)} / ${formatTime(total)}`;
    const play = byId("sound-editor-play");
    if (play) play.textContent = audio.paused ? "▶" : "❚❚";
  }

  function pointerPosition(event) {
    const element = canvas();
    const rect = element.getBoundingClientRect();
    return { x: clamp(event.clientX - rect.left, 0, rect.width), y: clamp(event.clientY - rect.top, 0, rect.height), width: rect.width, height: rect.height };
  }

  function handleAt(position) {
    const startX = xForTime(state.trim_start, position.width);
    const endX = xForTime(state.trim_end, position.width);
    for (const point of state.volume_points) {
      const pointX = xForTime(point.time, position.width);
      const pointY = yForVolume(point.volume, position.height);
      if (Math.abs(position.x - pointX) < 14 && Math.abs(position.y - pointY) < 14) return { kind: "volume", point };
    }
    if (Math.abs(position.x - startX) < 14) return "trim_start";
    if (Math.abs(position.x - endX) < 14) return "trim_end";
    if (state.duration) {
      const point = { time: timeForX(position.x, position.width), volume: volumeForY(position.y, position.height) };
      state.volume_points.push(point);
      state.volume_points.sort((a, b) => a.time - b.time);
      return { kind: "volume", point };
    }
    return null;
  }

  function updateFromPointer(position) {
    const time = timeForX(position.x, position.width);
    if (state.drag === "trim_start") state.trim_start = clamp(time, 0, state.trim_end - 0.01);
    if (state.drag === "trim_end") state.trim_end = clamp(time, state.trim_start + 0.01, state.duration);
    if (state.drag && state.drag.kind === "volume") {
      state.drag.point.time = time;
      state.drag.point.volume = volumeForY(position.y, position.height);
      state.volume_points.sort((a, b) => a.time - b.time);
      state.volume_start = state.volume_points[0].volume;
      state.volume_end = state.volume_points[state.volume_points.length - 1].volume;
    }
    draw();
    renderSpeed();
  }

  async function loadWaveform(url) {
    const audio = byId("sound-editor-audio");
    const token = ++state.loadToken;
    try {
      const response = await fetch(url);
      if (!response.ok) throw new Error(`HTTP ${response.status}`);
      const buffer = await response.arrayBuffer();
      const audioContext = new (window.AudioContext || window.webkitAudioContext)();
      const decoded = await audioContext.decodeAudioData(buffer.slice(0));
      if (token !== state.loadToken) {
        await audioContext.close();
        return;
      }
      const channel = decoded.getChannelData(0);
      const count = Math.min(1000, Math.max(240, Math.floor(canvas().clientWidth * 2)));
      const block = Math.max(1, Math.floor(channel.length / count));
      state.peaks = Array.from({ length: count }, (_, index) => {
        let peak = 0;
        const begin = index * block;
        const finish = Math.min(channel.length, begin + block);
        for (let sample = begin; sample < finish; sample += 1) peak = Math.max(peak, Math.abs(channel[sample]));
        return peak;
      });
      state.duration = decoded.duration || audio.duration || 0;
      state.trim_start = 0;
      state.trim_end = state.duration;
      state.volume_start = 1;
      state.volume_end = 1;
      state.volume_points = [{ time: 0, volume: 1 }, { time: state.duration, volume: 1 }];
      state.speed = 1;
      audio.playbackRate = 1;
      draw();
      renderSpeed();
      renderPlayer();
      setStatus(`Source ready. Drag orange edges to trim. Drag blue points to set volume. Duration ${state.duration.toFixed(2)}s.`);
      await audioContext.close();
    } catch (error) {
      if (token !== state.loadToken) return;
      setStatus(`The waveform could not load: ${error.message}`);
    }
  }

  function init() {
    if (!byId("sound-editor-root") || byId("sound-editor-ready")) return;
    byId("sound-editor-root").setAttribute("data-ready", "true");
    byId("sound-editor-shell").id = "sound-editor-ready";
    const audio = byId("sound-editor-audio");
    const element = canvas();
    const speed = byId("sound-editor-speed");
    audio.addEventListener("loadedmetadata", () => {
      state.duration = audio.duration || 0;
      audio.playbackRate = state.speed;
      draw();
      renderSpeed();
    });
    audio.addEventListener("error", () => setStatus("The editor could not load this source. Generate it again or use the main player."));
    audio.addEventListener("play", () => {
      if (audio.currentTime < state.trim_start || audio.currentTime >= state.trim_end) audio.currentTime = state.trim_start;
      updatePlaybackVolume();
      if (state.playbackContext && state.playbackContext.state === "suspended") state.playbackContext.resume();
    });
    audio.addEventListener("timeupdate", () => {
      if (state.trim_end > state.trim_start && audio.currentTime >= state.trim_end) {
        audio.pause();
        audio.currentTime = state.trim_start;
      }
      updatePlaybackVolume();
      renderPlayer();
    });
    audio.addEventListener("ended", renderPlayer);
    audio.addEventListener("pause", renderPlayer);
    audio.addEventListener("play", renderPlayer);
    element.addEventListener("pointerdown", (event) => {
      const position = pointerPosition(event);
      state.drag = handleAt(position);
      if (state.drag) element.setPointerCapture(event.pointerId);
    });
    element.addEventListener("pointermove", (event) => {
      if (!state.drag) return;
      updateFromPointer(pointerPosition(event));
    });
    element.addEventListener("pointerup", () => {
      state.drag = null;
      state.volume_points.sort((a, b) => a.time - b.time);
      postState();
    });
    element.addEventListener("pointercancel", () => { state.drag = null; });
    speed.addEventListener("input", () => {
      state.speed = Number(speed.value);
      audio.playbackRate = state.speed;
      updatePlaybackVolume();
      renderSpeed();
      postState();
    });
    const play = byId("sound-editor-play");
    const progress = byId("sound-editor-progress");
    if (play) play.addEventListener("click", async () => {
      if (audio.paused) {
        if (audio.currentTime < state.trim_start || audio.currentTime >= state.trim_end) audio.currentTime = state.trim_start;
        try {
          await ensurePlaybackGraph();
          await audio.play();
        } catch (_) {
          updatePlaybackVolume();
          try { await audio.play(); } catch (_) { setStatus("Playback was blocked. Click play again to start the sound."); }
        }
      } else audio.pause();
      renderPlayer();
    });
    if (progress) progress.addEventListener("input", () => {
      audio.currentTime = state.trim_start + Number(progress.value) * state.speed;
      renderPlayer();
    });
    const download = byId("sound-editor-download");
    const reset = byId("sound-editor-reset");
    if (download) download.addEventListener("click", () => {
      const target = findInDocuments("#download-edited-source button");
      if (target) target.click();
      else setStatus("Download is not ready yet.");
    });
    if (reset) reset.addEventListener("click", () => {
      state.trim_start = 0;
      state.trim_end = state.duration;
      state.volume_start = 1;
      state.volume_end = 1;
      state.volume_points = [{ time: 0, volume: 1 }, { time: state.duration, volume: 1 }];
      state.speed = 1;
      speed.value = "1";
      audio.playbackRate = 1;
      audio.currentTime = 0;
      renderPlayer();
      renderSpeed();
      draw();
      postState();
      setStatus("Edits reset. The source sound is unchanged until you apply an edit.");
    });
    window.addEventListener("resize", draw);

    let lastUrl = "";
    window.setInterval(() => {
      const url = sourceUrl();
      if (!url || url === lastUrl) return;
      lastUrl = url;
      state.loadToken += 1;
      state.duration = 0;
      state.peaks = [];
      draw();
      audio.src = url;
      audio.load();
      setStatus("Loading source waveform...");
      loadWaveform(url);
    }, 400);
    draw();
    renderSpeed();
    renderPlayer();
  }

  window.__soundEditor = {
    getState: () => ({
      trim_start: state.trim_start,
      trim_end: state.trim_end,
      volume_start: state.volume_start,
      volume_end: state.volume_end,
      volume_points: state.volume_points,
      speed: state.speed,
    }),
    ready: () => state.duration > 0,
    playbackState: () => ({
      context: state.playbackContext ? state.playbackContext.state : "native",
      gain: state.playbackGain ? state.playbackGain.gain.value : audioElement().volume,
      paused: audioElement().paused,
      currentTime: audioElement().currentTime,
    }),
  };
  window.__soundEditorInit = init;
  const watchEditor = () => {
    init();
    window.setTimeout(init, 500);
    window.setInterval(init, 300);
    const observer = new MutationObserver(() => init());
    observer.observe(document.body, { childList: true, subtree: true });
  };
  if (document.readyState === "loading") window.addEventListener("DOMContentLoaded", watchEditor);
  else watchEditor();
})();
</script>
"""

EDITOR_JS = "() => {" + EDITOR_HEAD.split("<script>\n", 1)[1].rsplit("</script>", 1)[0] + "}"

EDITOR_HTML = """
<div id="sound-editor-root">
  <div id="sound-editor-shell" class="sound-editor-shell">
    <div class="sound-editor-title">Edit Source Sound</div>
    <div class="sound-editor-toolbar">
      <button id="sound-editor-download" type="button" title="Download sound with current edits" aria-label="Download sound with current edits">⇩</button>
      <button id="sound-editor-reset" type="button" title="Reset all edits" aria-label="Reset all edits">↺</button>
    </div>
    <div id="sound-editor-status" class="sound-editor-status">Generate or select a source sound to begin.</div>
    <audio id="sound-editor-audio" preload="auto" style="display:none"></audio>
    <div class="sound-editor-player" role="group" aria-label="Edited source playback">
      <button id="sound-editor-play" type="button" aria-label="Play edited source">▶</button>
    <input id="sound-editor-progress" type="range" min="0" max="0.01" step="0.001" value="0" aria-label="Edited source position">
      <span id="sound-editor-player-time" class="sound-editor-player-time">0:00 / 0:00</span>
    </div>
    <canvas id="sound-editor-canvas" class="sound-editor-canvas" aria-label="Source sound waveform"></canvas>
    <label class="sound-editor-speed">Speed <input id="sound-editor-speed" type="range" min="0.25" max="4" step="0.05" value="1"><span id="sound-editor-speed-value">1.00x</span></label>
    <div id="sound-editor-duration" class="sound-editor-help">Edited length: 0.00s</div>
    <div class="sound-editor-help">Drag orange edges to trim. Click the waveform to add blue volume points, then drag them. The blue line shows volume changes.</div>
  </div>
</div>
<script>
  window.setInterval(() => {
    if (window.__soundEditorInit) window.__soundEditorInit();
  }, 300);
</script>
"""
