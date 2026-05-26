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
import { setAudioModeAsync, useAudioPlayer, useAudioPlayerStatus } from "expo-audio";

const DEFAULT_SERVER_URL = process.env.EXPO_PUBLIC_PHONE_LAB_SERVER_URL || "http://127.0.0.1:8765";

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

  const player = useAudioPlayer(null);
  const playerStatus = useAudioPlayerStatus(player);
  const activeCommandIdRef = useRef(null);
  const lastSeenRevisionRef = useRef(-1);
  const audioPrimedRef = useRef(false);
  const audioPrimePromiseRef = useRef(null);
  const playingRef = useRef(false);

  useEffect(() => {
    setPlaying(Boolean(playerStatus?.playing));
  }, [playerStatus?.playing]);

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
