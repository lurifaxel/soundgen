EDITOR_HEAD = """
<style>
  .sound-editor-shell {
    position: relative;
    border: 1px solid rgba(255, 255, 255, 0.12);
    border-radius: 18px;
    padding: 16px;
    background:
      linear-gradient(180deg, rgba(255,255,255,0.03), rgba(255,255,255,0.01)),
      linear-gradient(135deg, rgba(19, 21, 27, 0.94), rgba(11, 13, 18, 0.98));
    box-shadow: 0 18px 40px rgba(0, 0, 0, 0.24);
    color: #eef2f7;
    min-height: 360px;
  }

  .sound-editor-header {
    display: flex;
    justify-content: space-between;
    align-items: center;
    gap: 12px;
    margin-bottom: 12px;
    font-size: 13px;
    opacity: 0.9;
  }

  .sound-editor-chip {
    padding: 6px 10px;
    border-radius: 999px;
    background: rgba(255, 255, 255, 0.06);
    border: 1px solid rgba(255, 255, 255, 0.08);
    white-space: nowrap;
  }

  .sound-editor-track {
    position: relative;
    min-height: 220px;
    border-radius: 14px;
    overflow: hidden;
    background: rgba(255, 255, 255, 0.03);
  }

  .sound-editor-waveform {
    height: 220px;
  }

  .sound-editor-timeline {
    margin-top: 8px;
  }

  .sound-editor-overlay {
    position: absolute;
    inset: 0;
    pointer-events: none;
  }

  .sound-editor-volume-line {
    position: absolute;
    left: 0;
    right: 0;
    height: 0;
    border-top: 2px solid rgba(255, 175, 89, 0.95);
    box-shadow: 0 0 0 1px rgba(255, 175, 89, 0.25);
    pointer-events: auto;
    cursor: ns-resize;
  }

  .sound-editor-volume-line::before {
    content: "";
    position: absolute;
    right: 14px;
    top: -7px;
    width: 14px;
    height: 14px;
    border-radius: 50%;
    background: #ffaf59;
    box-shadow: 0 0 0 3px rgba(255, 175, 89, 0.18);
  }

  .sound-editor-volume-label {
    position: absolute;
    right: 36px;
    top: -18px;
    font-size: 11px;
    padding: 2px 6px;
    border-radius: 999px;
    background: rgba(15, 17, 22, 0.92);
    border: 1px solid rgba(255, 255, 255, 0.08);
    color: #fff;
    pointer-events: none;
  }

  .sound-editor-help {
    margin-top: 12px;
    display: grid;
    gap: 4px;
    font-size: 12px;
    color: rgba(238, 242, 247, 0.72);
  }

  .sound-editor-help strong {
    color: rgba(255, 255, 255, 0.96);
  }
</style>
<script type="module">
  import WaveSurfer from "https://unpkg.com/wavesurfer.js@7/dist/wavesurfer.esm.js";
  import RegionsPlugin from "https://unpkg.com/wavesurfer.js@7/dist/plugins/regions.esm.js";
  import TimelinePlugin from "https://unpkg.com/wavesurfer.js@7/dist/plugins/timeline.esm.js";

  const clamp = (value, min, max) => Math.min(max, Math.max(min, value));

  const state = {
    wavesurfer: null,
    region: null,
    volume: 1.0,
    duration: 0,
    sourceUrl: null,
    ready: false,
  };

  function getSourceUrlElement() {
    return document.querySelector("#source-url-box input");
  }

  function getState() {
    if (!state.wavesurfer) {
      return { trim_start: 0, trim_end: 0, volume: 1 };
    }
    const region = state.region;
    return {
      trim_start: region ? region.start : 0,
      trim_end: region ? region.end : state.duration,
      volume: state.volume,
    };
  }

  function syncVolumeLine(trackEl) {
    const line = trackEl.querySelector(".sound-editor-volume-line");
    const label = trackEl.querySelector(".sound-editor-volume-label");
    if (!line) return;
    const height = trackEl.getBoundingClientRect().height || 1;
    const volume = clamp(state.volume, 0, 2);
    const y = height * (1 - volume / 2);
    line.style.top = `${y}px`;
    if (label) {
      label.textContent = `${volume.toFixed(2)}x`;
      label.style.top = `${Math.max(0, y - 18)}px`;
    }
  }

  function setVolumeFromPointer(trackEl, clientY) {
    const rect = trackEl.getBoundingClientRect();
    const normalized = clamp((clientY - rect.top) / rect.height, 0, 1);
    state.volume = clamp((1 - normalized) * 2, 0, 2);
    syncVolumeLine(trackEl);
  }

  function ensureSingleRegion(regions) {
    regions.clearRegions();
    const region = regions.addRegion({
      start: 0,
      end: state.duration,
      drag: true,
      resize: true,
      color: "rgba(255, 175, 89, 0.18)",
    });
    bindRegion(region);
  }

  function bindRegion(region) {
    if (state.region && state.region !== region) {
      state.region.remove();
    }
    state.region = region;
    region.on("remove", () => {
      if (state.region === region) {
        state.region = null;
      }
    });
  }

  async function loadUrl(url) {
    if (!state.wavesurfer || !url || url === state.sourceUrl) return;
    state.sourceUrl = url;
    state.ready = false;
    state.region = null;
    try {
      await state.wavesurfer.load(url);
    } catch (error) {
      console.error("Failed to load source audio:", error);
    }
  }

  function updateStatus(text) {
    const el = document.getElementById("sound-editor-status");
    if (el) el.textContent = text;
  }

  function initEditor() {
    const root = document.getElementById("sound-editor-root");
    if (!root || state.wavesurfer) return;

    root.innerHTML = `
      <div class="sound-editor-shell">
        <div class="sound-editor-header">
          <div id="sound-editor-status" class="sound-editor-chip">Load a source to start editing.</div>
          <div class="sound-editor-chip">Drag inside the waveform to trim. Drag the orange line to set volume.</div>
        </div>
        <div class="sound-editor-track" id="sound-editor-track">
          <div id="sound-editor-waveform" class="sound-editor-waveform"></div>
          <div id="sound-editor-overlay" class="sound-editor-overlay">
            <div class="sound-editor-volume-line">
              <div class="sound-editor-volume-label">1.00x</div>
            </div>
          </div>
        </div>
        <div id="sound-editor-timeline" class="sound-editor-timeline"></div>
        <div class="sound-editor-help">
          <div><strong>Trim:</strong> drag a range on the waveform and resize the left/right edges.</div>
          <div><strong>Volume:</strong> drag the orange line up or down.</div>
        </div>
      </div>
    `;

    const waveformEl = document.getElementById("sound-editor-waveform");
    const timelineEl = document.getElementById("sound-editor-timeline");
    const trackEl = document.getElementById("sound-editor-track");
    const overlayEl = document.getElementById("sound-editor-overlay");
    const volumeLine = overlayEl.querySelector(".sound-editor-volume-line");
    let activePointer = null;

    const regions = RegionsPlugin.create();
    const timeline = TimelinePlugin.create({ container: timelineEl });
    const wavesurfer = WaveSurfer.create({
      container: waveformEl,
      height: 220,
      waveColor: "rgba(144, 157, 176, 0.65)",
      progressColor: "#ffaf59",
      cursorColor: "rgba(255,255,255,0.9)",
      barWidth: 2,
      barGap: 1,
      barRadius: 2,
      minPxPerSec: 40,
      normalize: true,
      dragToSeek: true,
      interact: true,
      plugins: [regions, timeline],
    });

    state.wavesurfer = wavesurfer;
    regions.enableDragSelection({
      drag: true,
      resize: true,
      color: "rgba(255, 175, 89, 0.18)",
    });
    regions.on("region-created", (region) => {
      bindRegion(region);
    });

    const resizeObserver = new ResizeObserver(() => syncVolumeLine(trackEl));
    resizeObserver.observe(trackEl);

    wavesurfer.on("ready", () => {
      state.duration = wavesurfer.getDuration() || 0;
      state.ready = true;
      ensureSingleRegion(regions);
      state.volume = 1.0;
      syncVolumeLine(trackEl);
      updateStatus(`Source ready. Duration ${state.duration.toFixed(2)}s.`);
    });

    wavesurfer.on("error", (error) => {
      console.error(error);
      updateStatus("Failed to load source audio.");
    });

    overlayEl.addEventListener("pointerdown", (event) => {
      activePointer = event.pointerId;
      overlayEl.setPointerCapture(event.pointerId);
      setVolumeFromPointer(trackEl, event.clientY);
      event.preventDefault();
      event.stopPropagation();
    });

    overlayEl.addEventListener("pointermove", (event) => {
      if (activePointer !== event.pointerId) return;
      setVolumeFromPointer(trackEl, event.clientY);
    });

    overlayEl.addEventListener("pointerup", (event) => {
      if (activePointer !== event.pointerId) return;
      activePointer = null;
      try { overlayEl.releasePointerCapture(event.pointerId); } catch {}
      setVolumeFromPointer(trackEl, event.clientY);
    });

    overlayEl.addEventListener("pointercancel", () => {
      activePointer = null;
    });

    const clearSelection = () => {
      if (state.duration > 0) {
        ensureSingleRegion(regions);
      }
    };

    const clearButton = document.createElement("button");
    clearButton.type = "button";
    clearButton.textContent = "Reset Trim";
    clearButton.className = "sound-editor-chip";
    clearButton.style.cursor = "pointer";
    clearButton.addEventListener("click", clearSelection);

    const playButton = document.createElement("button");
    playButton.type = "button";
    playButton.textContent = "Play / Pause";
    playButton.className = "sound-editor-chip";
    playButton.style.cursor = "pointer";
    playButton.addEventListener("click", () => wavesurfer.playPause());

    const header = root.querySelector(".sound-editor-header");
    header.insertBefore(playButton, header.firstChild);
    header.insertBefore(clearButton, playButton.nextSibling);

    const sourceUrlInput = getSourceUrlElement();
    if (sourceUrlInput) {
      const observer = new MutationObserver(() => loadUrl(sourceUrlInput.value));
      observer.observe(sourceUrlInput, { attributes: true, attributeFilter: ["value"] });
      setInterval(() => loadUrl(sourceUrlInput.value), 600);
      loadUrl(sourceUrlInput.value);
    }

    syncVolumeLine(trackEl);
  }

  window.__soundEditor = {
    getState,
    ready: () => state.ready,
  };

  const boot = () => {
    initEditor();
    const root = document.getElementById("sound-editor-root");
    if (root) {
      syncVolumeLine(document.getElementById("sound-editor-track"));
    }
  };

  window.addEventListener("load", () => {
    setTimeout(boot, 400);
    setTimeout(boot, 1200);
  });
</script>
"""

EDITOR_HTML = """
<div id="sound-editor-root"></div>
"""
