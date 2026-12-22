// Turn what the native module sends into plain values, with defaults for anything missing.

export function decodeBufferEvent(event) {
  const source = event || {};
  return {
    encoding: source.encoding || 'int16',
    sampleRate: numberOr(source.sampleRate, 48000),
    channels: numberOr(source.channels, 1),
    timestamp: numberOr(source.timestamp, 0),
    data: decodeBytes(source.data || null),
  };
}

export function decodeStatusEvent(event) {
  const source = event && typeof event === 'object' ? event : null;
  if (!source) {
    return { ...statusFields({}), isStreaming: false, detail: 'unknown' };
  }
  return statusFields(source);
}

function statusFields(source) {
  return {
    isStreaming: Boolean(source.isStreaming),
    activeSourceValue: numberOr(source.activeSourceValue, -1),
    updatedAtMs: numberOr(source.updatedAtMs, null),
    bufferCount: numberOr(source.bufferCount, null),
    lastBufferAtMs: numberOr(source.lastBufferAtMs, null),
    lastBufferAgeMs: numberOr(source.lastBufferAgeMs, null),
    lastReadBytes: numberOr(source.lastReadBytes, null),
    detail: typeof source.detail === 'string' ? source.detail : 'status',
  };
}

function numberOr(value, fallback) {
  return typeof value === 'number' ? value : fallback;
}

function decodeBytes(data) {
  if (data && typeof data.base64 === 'string') {
    return decodeBase64(data.base64);
  }
  if (data && typeof data.byteLength === 'number') {
    return new Uint8Array(data.byteLength);
  }
  return null;
}

function decodeBase64(text) {
  if (typeof globalThis.atob !== 'function') {
    return new Uint8Array(0);
  }
  return Uint8Array.from(globalThis.atob(text), (character) => character.charCodeAt(0));
}
