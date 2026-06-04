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
import {
  requestRecordingPermissionsAsync,
  setAudioModeAsync,
  useAudioPlayer,
  useAudioStream,
} from "expo-audio";

const DEFAULT_SERVER_URL = process.env.EXPO_PUBLIC_PHONE_LAB_SERVER_URL || "http://127.0.0.1:8765";
const LOW_FREQ_MIN_HZ = 40;
const LOW_FREQ_MAX_HZ = 260;
const LOW_FREQ_STEP_HZ = 5;
const LOW_FREQ_WINDOW_SEC = 1.0;
const LOW_FREQ_UPDATE_MS = 500;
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

function MicMeterPanel({ onStatus, targetToneFrequencyHz }) {
  const [localStatus, setLocalStatus] = useState({
    ok: false,
    rms_dbfs: -120,
    peak_dbfs: -120,
    sample_rate: 48000,
    updated_at_ms: null,
    detail: "Starting mic meter...",
  });
  const [starting, setStarting] = useState(true);
  const [streaming, setStreaming] = useState(false);
  const lastMicUiUpdateRef = useRef(0);
  const micStatusRef = useRef(localStatus);
  const micAnalysisSamplesRef = useRef([]);
  const lastLowFrequencyUpdateRef = useRef(0);
  const lowFrequencyHistoryRef = useRef([]);
  const lastTargetToneUpdateRef = useRef(0);
  const targetToneHistoryRef = useRef([]);

  const { stream: micStream } = useAudioStream({
    sampleRate: 48000,
    channels: 1,
    encoding: "float32",
    onBuffer: (buffer) => {
      const sampleRate = Number(buffer.sampleRate || 48000);
      const analysisSampleRate = sampleRate / LOW_FREQ_DECIMATION;
      const levels = rmsDbfsFromFloat32(buffer.data);
      const frames = new Float32Array(buffer.data);
      const analysisSamples = micAnalysisSamplesRef.current;
      for (let index = 0; index < frames.length; index += LOW_FREQ_DECIMATION) {
        analysisSamples.push(Number(frames[index]));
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
            targetToneTelemetry = {
              ...targetToneEstimate,
              stability: computeStability(history),
              updated_at_ms: Date.now(),
            };
          }
        }
      } else {
        targetToneTelemetry = null;
      }
      const next = {
        ok: true,
        rms_dbfs: levels.rms_dbfs,
        peak_dbfs: levels.peak_dbfs,
        sample_rate: sampleRate,
        updated_at_ms: Date.now(),
        detail: "Mic meter active",
        is_streaming: true,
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
    targetToneHistoryRef.current = [];
    lastTargetToneUpdateRef.current = 0;
  }, [targetToneFrequencyHz]);

  return (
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
        Mic stream: {localStatus.ok ? "streaming" : "stopped"}
      </Text>
    </View>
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
  });
  const [micMeterEnabled, setMicMeterEnabled] = useState(false);

  const player = useAudioPlayer(null);
  const activeCommandIdRef = useRef(null);
  const lastSeenRevisionRef = useRef(-1);
  const audioPrimedRef = useRef(false);
  const audioPrimePromiseRef = useRef(null);
  const playingRef = useRef(false);
  const micStatusRef = useRef(micStatus);

  useEffect(() => {
    micStatusRef.current = micStatus;
  }, [micStatus]);

  async function stopPlayback() {
    activeCommandIdRef.current = null;
    playingRef.current = false;
    setPlaying(false);
    player.loop = false;
    player.pause();
  }

  async function sendHeartbeat(url, state) {
    try {
      await fetch(`${url}/api/phone-heartbeat`, {
        method: "POST",
        headers: {
          Accept: "application/json",
          "Content-Type": "application/json",
        },
        body: JSON.stringify({
          screen: "phone-noise-source",
          connection_state: "connected",
          audio_primed: audioPrimedRef.current,
          playing: playingRef.current,
          server_url: url,
          revision: Number(state?.revision ?? -1),
          current_command_kind: state?.current_command?.kind || "unknown",
          mic_meter: {
            ...micStatusRef.current,
            is_streaming: Boolean(micStatusRef.current.ok),
            low_frequency_estimate: micStatusRef.current.low_frequency_estimate || null,
            low_frequency_telemetry: micStatusRef.current.low_frequency_telemetry || null,
          },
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
        } else if (state.current_command?.kind === "stop") {
          await stopPlayback();
          setConnectionDetail("Received stop command from Mac.");
        }
      }
    } catch (error) {
      setConnectionState("disconnected");
      setLastError(String(error?.message || error));
    }
  }

  useEffect(() => {
    let cancelled = false;
    let timer = null;

    async function tick() {
      const url = normalizeUrl(serverUrl);
      if (!url) {
        return;
      }
      await refreshState(url);
    }

    async function start() {
      if (!cancelled) {
        await tick();
        if (!cancelled) {
          timer = setInterval(() => {
            tick();
          }, 500);
        }
      }
    }

    start();
    return () => {
      cancelled = true;
      if (timer) {
        clearInterval(timer);
      }
      void stopPlayback();
    };
    // Intentionally only react to the server URL.
  }, [serverUrl]);

  const stateSummary = currentState?.current_command || null;
  const targetToneFrequencyHz = isPlayToneCommand(currentState?.current_command)
    ? Number(currentState.current_command.frequency_hz)
    : null;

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
              <Text style={styles.commandLine}>Tone: {Number(stateSummary.frequency_hz || 0).toFixed(1)} Hz</Text>
              <Text style={styles.commandLine}>Amplitude: {Number(stateSummary.amplitude || 0).toFixed(2)}</Text>
              <Text style={styles.commandLine}>Audio URL: {stateSummary.audio_url || "<none>"}</Text>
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
            Mic meter: {micStatus.detail}
          </Text>
          {micMeterEnabled ? <MicMeterPanel onStatus={setMicStatus} targetToneFrequencyHz={targetToneFrequencyHz} /> : null}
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
