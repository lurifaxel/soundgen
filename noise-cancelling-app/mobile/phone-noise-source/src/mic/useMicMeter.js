// Run the microphone while the meter is on, and report what it hears.
//
//   1. Start the native microphone stream          pcm_mic_source.js
//   2. Turn each buffer into readings              processBuffer.js
//   3. Arm, fill and upload raw recordings         rawCapture.js

import { useEffect, useRef, useState } from "react";
import { requestRecordingPermissionsAsync, setAudioModeAsync } from "expo-audio";

import { usePcmMicStream } from "./pcm_mic_source";
import { createMicSession } from "./session";
import { processBuffer } from "./processBuffer";
import { armCapture, captureStatus, uploadCapture } from "./rawCapture";
import { failedStatus, startingStatus, streamStatus, warmingUpStatus } from "./statuses";

export function useMicMeter(settings) {
  const { onStatus, targetToneFrequencyHz, micConfig } = settings;
  const [localStatus, setLocalStatus] = useState(startingStatus);
  const [starting, setStarting] = useState(true);
  const [streaming, setStreaming] = useState(false);
  const sessionRef = useRef(null);
  sessionRef.current = sessionRef.current || createMicSession(localStatus);
  const session = sessionRef.current;

  // Keep the latest status, and show it here and on the main screen.
  function publish(status) {
    session.status = status;
    setLocalStatus(status);
    onStatus(status);
  }

  const audioSource = micConfig?.audio_source || "default";
  const { stream } = usePcmMicStream({
    sampleRate: 48000,
    channels: 1,
    encoding: "int16",
    audioSource,
    onStatus: (status) => {
      if (!status?.isStreaming) {
        session.clock.id = null;
      }
      publish(streamStatus(session.status, status));
    },
    onBuffer: (buffer) => processBuffer(session, buffer, { ...settings, audioSource, publish }),
  });

  async function startStream(isCancelled) {
    const permission = await requestRecordingPermissionsAsync();
    if (!permission.granted) {
      publish(failedStatus("Microphone permission denied", captureStatus(session)));
      return;
    }
    await setAudioModeAsync({
      allowsRecording: true,
      playsInSilentMode: true,
      shouldPlayInBackground: false,
      interruptionMode: "mixWithOthers",
    });
    if (!isCancelled()) {
      await stream.start();
      setStreaming(true);
      publish(warmingUpStatus(audioSource, captureStatus(session)));
    }
  }

  useEffect(() => {
    let cancelled = false;
    startStream(() => cancelled)
      .catch((error) => {
        const detail = `Mic meter failed: ${String(error?.message || error)}`;
        publish(failedStatus(detail, captureStatus(session)));
      })
      .finally(() => {
        if (!cancelled) {
          setStarting(false);
        }
      });
    return () => {
      cancelled = true;
      try {
        stream.stop();
      } catch {
        // Stream may already be stopped during hot reload.
      }
    };
  }, [stream, onStatus]);

  useAudioSourceSwitch(stream, micConfig?.audio_source);

  useEffect(() => {
    session.targetTone.history = [];
    session.targetTone.lastUpdateMs = 0;
  }, [targetToneFrequencyHz]);

  useRawCapture(session, settings, publish);

  return { status: localStatus, starting, streaming };
}

// Reconfigure the same AudioRecord for a new source; the stream is not recreated.
function useAudioSourceSwitch(stream, audioSource) {
  useEffect(() => {
    if (!stream || typeof stream.setAudioSource !== "function") {
      return;
    }
    const wanted = audioSource || "default";
    try {
      void stream.setAudioSource(wanted);
    } catch (error) {
      console.log(`[mic-source] setAudioSource failed for ${wanted}: ${String(error?.message || error)}`);
    }
  }, [stream, audioSource]);
}

// Arm a recording when the Mac asks for one, and upload whatever there is when time is up.
function useRawCapture(session, { rawCaptureConfig: config, rawCaptureConfigKey: key, serverUrl }, publish) {
  const lastLoggedKeyRef = useRef("");

  useEffect(() => {
    const logKey = `${key}:${config ? config.capture_id : "disabled"}`;
    if (lastLoggedKeyRef.current !== logKey) {
      lastLoggedKeyRef.current = logKey;
      console.log(
        `[raw-capture] config ${config ? "received" : "cleared"} key=${key} capture=${config ? config.capture_id : "<none>"}`,
      );
    }
    armCapture(session, config, publish);
    if (!config) {
      return undefined;
    }
    const flush = () => void uploadCapture(session, session.rawCapture, { serverUrl, publish, force: true });
    const timer = setTimeout(flush, Math.max(1000, (config.target_duration_sec + 1.0) * 1000));
    return () => {
      clearTimeout(timer);
      flush();
    };
  }, [key]);
}
