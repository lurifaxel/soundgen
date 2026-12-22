// Follow the Mac server: take each new command once, and report back every second.
//
// The server pushes changes over an event stream; polling is the fallback.

import { useEffect, useRef, useState } from "react";

import { normalizeUrl } from "../commands";
import { openStateStream } from "./stateStream";
import { sendHeartbeat } from "./heartbeat";

const DEFAULT_SERVER_URL = process.env.EXPO_PUBLIC_PHONE_LAB_SERVER_URL || "http://127.0.0.1:8765";

export function useServerConnection(phone) {
  const [serverUrl, setServerUrl] = useState(DEFAULT_SERVER_URL);
  const [serverInput, setServerInput] = useState(DEFAULT_SERVER_URL);
  const [connectionState, setConnectionState] = useState("idle");
  const [currentState, setCurrentState] = useState(null);
  const [lastStateRefreshAt, setLastStateRefreshAt] = useState(null);
  const [lastCommandChangeAt, setLastCommandChangeAt] = useState(null);
  const lastSeenRevisionRef = useRef(-1);
  const currentStateRef = useRef(currentState);

  useEffect(() => {
    currentStateRef.current = currentState;
  }, [currentState]);

  // Take in one snapshot of the server, and obey its command if it is new.
  async function applyState(url, state) {
    setCurrentState(state);
    setLastStateRefreshAt(new Date());
    setConnectionState("connected");
    phone.setLastError("");
    phone.setConnectionDetail(`Connected to ${state.base_url}. Revision ${state.revision}.`);
    void sendHeartbeat(url, state, phone.report());
    const revision = Number(state.revision ?? -1);
    if (revision !== lastSeenRevisionRef.current) {
      lastSeenRevisionRef.current = revision;
      setLastCommandChangeAt(new Date());
      await phone.obey(state.current_command);
    }
  }

  async function refreshState(url) {
    try {
      const response = await fetch(`${url}/api/state`, { headers: { Accept: "application/json" } });
      if (!response.ok) {
        throw new Error(`HTTP ${response.status}`);
      }
      const state = await response.json();
      await applyState(url, state);
      return state;
    } catch (error) {
      setConnectionState("disconnected");
      phone.setLastError(String(error?.message || error));
      return null;
    }
  }

  useEffect(() => {
    let cancelled = false;
    let stream = null;
    let heartbeatTimer = null;
    const url = normalizeUrl(serverUrl);

    async function start() {
      if (!url) {
        return;
      }
      await refreshState(url); // seeds the screen; failures are shown there
      if (cancelled) {
        return;
      }
      stream = openStateStream(url, {
        onState: (state) => void applyState(url, state),
        poll: () => refreshState(url),
      });
      heartbeatTimer = setInterval(() => void sendHeartbeat(url, currentStateRef.current, phone.report()), 1000);
    }

    void start();
    return () => {
      cancelled = true;
      stream?.close();
      clearInterval(heartbeatTimer);
      void phone.stopPlayback();
    };
    // Intentionally only react to the server URL.
  }, [serverUrl]);

  function connect() {
    lastSeenRevisionRef.current = -1;
    setServerUrl(normalizeUrl(serverInput));
  }

  return {
    serverUrl,
    serverInput,
    setServerInput,
    connect,
    connectionState,
    currentState,
    lastStateRefreshAt,
    lastCommandChangeAt,
  };
}
