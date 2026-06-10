import { useEffect, useRef, useState } from 'react';
import { useReleasingSharedObject } from 'expo-modules-core';
import { NativeModulesProxy } from 'expo-modules-core';

const NATIVE_MODULE_NAME = 'ExpoPcmMicSource';

function resolveModule() {
  if (NativeModulesProxy && NativeModulesProxy[NATIVE_MODULE_NAME]) {
    return NativeModulesProxy[NATIVE_MODULE_NAME];
  }
  // Allow the module to be mocked in tests / non-Android environments.
  return null;
}

function getConstants() {
  const native = resolveModule();
  if (!native) {
    return {
      supportedSources: [
        'default',
        'mic',
        'unprocessed',
        'voice_recognition',
        'voice_communication',
        'voice_performance',
      ],
      supportedEncodings: ['int16', 'float32'],
      bufferEvent: 'pcmMicBuffer',
      statusEvent: 'pcmMicStatus',
    };
  }
  // Constants are exposed directly on the proxy in v56.
  const constants = native.PcmMicSource || native;
  if (constants && Array.isArray(constants.supportedSources)) {
    return constants;
  }
  return native.constants || native;
}

const SHARED_OBJECT_NAME = 'PcmMicSource';

function createPcmMicSource(options) {
  const native = resolveModule();
  if (!native || !native[SHARED_OBJECT_NAME]) {
    throw new Error(
      'ExpoPcmMicSource native module is not available. The dev client must be rebuilt after adding the module.',
    );
  }
  return new native[SHARED_OBJECT_NAME](
    options.sampleRate,
    options.channels,
    options.encoding,
    options.audioSource,
  );
}

/**
 * Hook that creates a native audio stream for real-time PCM microphone capture on a
 * configurable `MediaRecorder.AudioSource`. API mirrors `useAudioStream` from
 * `expo-audio` so existing consumers can swap with a one-line change.
 *
 * @param {object} options
 * @param {number} [options.sampleRate=48000]
 * @param {number} [options.channels=1]
 * @param {"int16"|"float32"} [options.encoding="int16"]
 * @param {string} [options.audioSource="default"]
 * @param {(buffer: { data: ArrayBuffer | ArrayBufferView, sampleRate: number, channels: number, timestamp: number }) => void} [options.onBuffer]
 */
export function usePcmMicStream(options = {}) {
  const {
    sampleRate = 48000,
    channels = 1,
    encoding = 'int16',
    audioSource = 'default',
    onBuffer,
  } = options;

  const onBufferRef = useRef(onBuffer);
  onBufferRef.current = onBuffer;

  const stream = useReleasingSharedObject(
    () => createPcmMicSource({ sampleRate, channels, encoding, audioSource }),
    [sampleRate, channels, encoding, audioSource],
  );

  const [isStreaming, setIsStreaming] = useState(false);
  const constants = getConstants();
  const bufferEvent = (constants && constants.bufferEvent) || 'pcmMicBuffer';
  const statusEvent = (constants && constants.statusEvent) || 'pcmMicStatus';

  useEffect(() => {
    if (!stream) {
      return undefined;
    }
    const statusSub = stream.addListener(statusEvent, (status) => {
      setIsStreaming(Boolean(status && status.isStreaming));
    });
    const bufferSub = stream.addListener(bufferEvent, (buffer) => {
      if (onBufferRef.current) {
        onBufferRef.current(buffer);
      }
    });
    return () => {
      statusSub.remove();
      bufferSub.remove();
    };
  }, [stream && stream.id, bufferEvent, statusEvent]);

  return { stream, isStreaming };
}

export const constants = getConstants();
export const NATIVE_MODULE = NATIVE_MODULE_NAME;
export const SHARED_OBJECT = SHARED_OBJECT_NAME;
