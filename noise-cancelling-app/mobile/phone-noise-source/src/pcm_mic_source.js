import { useEffect, useMemo, useRef, useState } from 'react';
import { NativeEventEmitter, NativeModules } from 'react-native';

const NATIVE_MODULE_NAME = 'PcmMicSource';
export const PCM_MIC_JS_MARKER = 'pcm-js-lifecycle-2026-06-17_15-43';
export const PCM_MIC_EXPECTED_NATIVE_MARKER = 'pcm-native-lifecycle-2026-06-17_15-43';

function resolveNativeModule() {
  if (NativeModules && NativeModules[NATIVE_MODULE_NAME]) {
    return NativeModules[NATIVE_MODULE_NAME];
  }
  return null;
}

/**
 * Hook that creates a native audio stream for real-time PCM microphone capture on a
 * configurable `MediaRecorder.AudioSource`. API mirrors `useAudioStream` from
 * `expo-audio` so existing consumers can swap with a one-line change.
 *
 * The returned `stream` object has the imperative surface (`start()`, `stop()`,
 * `setAudioSource(name)`) that the host app already calls.
 *
 * @param {object} options
 * @param {number} [options.sampleRate=48000]
 * @param {number} [options.channels=1]
 * @param {"int16"|"float32"} [options.encoding="int16"]
 * @param {string} [options.audioSource="default"]
 * @param {(status: object) => void} [options.onStatus]
 * @param {(buffer: { encoding: string, sampleRate: number, channels: number, timestamp: number, data: Uint8Array | null }) => void} [options.onBuffer]
 */
export function usePcmMicStream(options = {}) {
  const {
    sampleRate = 48000,
    channels = 1,
    encoding = 'int16',
    audioSource = 'default',
    onStatus,
    onBuffer,
  } = options;

  const onBufferRef = useRef(onBuffer);
  onBufferRef.current = onBuffer;
  const onStatusRef = useRef(onStatus);
  onStatusRef.current = onStatus;
  const desiredAudioSourceRef = useRef(audioSource);
  desiredAudioSourceRef.current = audioSource;

  const [isStreaming, setIsStreaming] = useState(false);
  const [error, setError] = useState(null);

  // We hold the live native module + emitter in refs so the imperative handle the
  // host sees is stable across renders but always points at the current
  // subscription.
  const nativeRef = useRef(null);
  const emitterRef = useRef(null);
  const streamStateRef = useRef({
    id: null,
    activeSourceValue: -1,
    sampleRate,
    channels,
  });
  const createPromiseRef = useRef(null);
  const setIsStreamingRef = useRef(setIsStreaming);
  setIsStreamingRef.current = setIsStreaming;

  useEffect(() => {
    const native = resolveNativeModule();
    if (!native) {
      setError(new Error(
        'PcmMicSource native module is not available. The dev client must be rebuilt after adding the module.',
      ));
      return undefined;
    }
    nativeRef.current = native;
    setError(null);

    let cancelled = false;
    let bufferSub = null;
    let statusSub = null;

    (async () => {
      try {
        const initialAudioSource = desiredAudioSourceRef.current || audioSource;
        console.log('[pcm-mic] create start source=' + initialAudioSource);
        const createResult = await native.create({
          sampleRate,
          channels,
          encoding,
          audioSource: initialAudioSource,
        });
        if (cancelled) {
          return;
        }
        streamStateRef.current = {
          id: createResult.id,
          activeSourceValue: createResult.activeSourceValue,
          sampleRate: createResult.sampleRate,
          channels: createResult.channels,
        };
        const emitter = new NativeEventEmitter(native);
        emitterRef.current = emitter;
        bufferSub = emitter.addListener('pcmMicBuffer', (event) => {
          if (onBufferRef.current) {
            onBufferRef.current(decodeBufferEvent(event));
          }
        });
        statusSub = emitter.addListener('pcmMicStatus', (event) => {
          const nextStatus = decodeStatusEvent(event);
          setIsStreamingRef.current(Boolean(nextStatus.isStreaming));
          if (onStatusRef.current) {
            onStatusRef.current(nextStatus);
          }
        });
        console.log('[pcm-mic] create ok id=' + createResult.id);
        const desiredSource = desiredAudioSourceRef.current || initialAudioSource;
        if (desiredSource !== initialAudioSource) {
          await native.setAudioSource(desiredSource);
          console.log('[pcm-mic] set pending source=' + desiredSource);
        }
        // Start capture on the new instance.
        await native.start();
        console.log('[pcm-mic] start ok');
      } catch (err) {
        if (!cancelled) {
          setError(err);
        }
      }
    })();

    return () => {
      cancelled = true;
      if (bufferSub) {
        try { bufferSub.remove(); } catch (_) { /* noop */ }
      }
      if (statusSub) {
        try { statusSub.remove(); } catch (_) { /* noop */ }
      }
      try { native.stop(); } catch (_) { /* noop */ }
      if (emitterRef.current) {
        try { emitterRef.current.removeAllListeners('pcmMicBuffer'); } catch (_) { /* noop */ }
        try { emitterRef.current.removeAllListeners('pcmMicStatus'); } catch (_) { /* noop */ }
      }
      nativeRef.current = null;
      emitterRef.current = null;
      setIsStreamingRef.current(false);
    };
  }, [sampleRate, channels, encoding]);

  // Build the imperative stream handle. It is a plain object, not the native
  // module itself, so the host can call `await stream.start()` etc. without
  // surprising the rest of the hook's state.
  const stream = useMemo(() => ({
    get id() { return streamStateRef.current.id; },
    get activeSourceValue() { return streamStateRef.current.activeSourceValue; },
    get sampleRate() { return streamStateRef.current.sampleRate; },
    get channels() { return streamStateRef.current.channels; },
    start() {
      const native = nativeRef.current;
      if (!native) {
        return Promise.reject(new Error('PcmMicSource native module is not available'));
      }
      return native.start();
    },
    stop() {
      const native = nativeRef.current;
      if (!native) {
        return Promise.resolve(false);
      }
      return native.stop();
    },
    setAudioSource(name) {
      desiredAudioSourceRef.current = name || 'default';
      const native = nativeRef.current;
      if (!native) {
        return Promise.resolve(false);
      }
      return native.setAudioSource(desiredAudioSourceRef.current);
    },
  }), []);

  return { stream, isStreaming, error };
}

export async function getPcmMicRuntimeInfo() {
  const native = resolveNativeModule();
  if (!native) {
    return {
      js_marker: PCM_MIC_JS_MARKER,
      expected_native_marker: PCM_MIC_EXPECTED_NATIVE_MARKER,
      native_available: false,
      native_marker: null,
      error: 'PcmMicSource native module is not available',
    };
  }
  if (typeof native.getRuntimeInfo !== 'function') {
    return {
      js_marker: PCM_MIC_JS_MARKER,
      expected_native_marker: PCM_MIC_EXPECTED_NATIVE_MARKER,
      native_available: true,
      native_marker: null,
      error: 'PcmMicSource.getRuntimeInfo is not available',
    };
  }
  try {
    const info = await native.getRuntimeInfo();
    return {
      ...info,
      js_marker: PCM_MIC_JS_MARKER,
      expected_native_marker: PCM_MIC_EXPECTED_NATIVE_MARKER,
      native_available: true,
      error: null,
    };
  } catch (error) {
    return {
      js_marker: PCM_MIC_JS_MARKER,
      expected_native_marker: PCM_MIC_EXPECTED_NATIVE_MARKER,
      native_available: true,
      native_marker: null,
      error: String(error?.message || error),
    };
  }
}

function decodeBufferEvent(event) {
  const data = event && event.data ? event.data : null;
  let bytes = null;
  if (data && typeof data.base64 === 'string') {
    if (typeof globalThis.atob === 'function') {
      const binary = globalThis.atob(data.base64);
      const len = binary.length;
      bytes = new Uint8Array(len);
      for (let i = 0; i < len; i += 1) {
        bytes[i] = binary.charCodeAt(i);
      }
    } else {
      bytes = new Uint8Array(0);
    }
  } else if (data && typeof data.byteLength === 'number') {
    bytes = new Uint8Array(data.byteLength);
  }
  return {
    encoding: event && event.encoding ? event.encoding : 'int16',
    sampleRate: event && typeof event.sampleRate === 'number' ? event.sampleRate : 48000,
    channels: event && typeof event.channels === 'number' ? event.channels : 1,
    timestamp: event && typeof event.timestamp === 'number' ? event.timestamp : 0,
    data: bytes,
  };
}

function decodeStatusEvent(event) {
  if (!event || typeof event !== 'object') {
    return {
      isStreaming: false,
      activeSourceValue: -1,
      updatedAtMs: null,
      bufferCount: null,
      lastBufferAtMs: null,
      lastBufferAgeMs: null,
      lastReadBytes: null,
      detail: 'unknown',
    };
  }
  return {
    isStreaming: Boolean(event.isStreaming),
    activeSourceValue: typeof event.activeSourceValue === 'number' ? event.activeSourceValue : -1,
    updatedAtMs: typeof event.updatedAtMs === 'number' ? event.updatedAtMs : null,
    bufferCount: typeof event.bufferCount === 'number' ? event.bufferCount : null,
    lastBufferAtMs: typeof event.lastBufferAtMs === 'number' ? event.lastBufferAtMs : null,
    lastBufferAgeMs: typeof event.lastBufferAgeMs === 'number' ? event.lastBufferAgeMs : null,
    lastReadBytes: typeof event.lastReadBytes === 'number' ? event.lastReadBytes : null,
    detail: typeof event.detail === 'string' ? event.detail : 'status',
  };
}

export const NATIVE_MODULE = NATIVE_MODULE_NAME;
export const PCM_MIC_BUFFER_EVENT = 'pcmMicBuffer';
export const PCM_MIC_STATUS_EVENT = 'pcmMicStatus';
