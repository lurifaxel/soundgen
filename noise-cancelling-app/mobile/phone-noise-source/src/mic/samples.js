// Read the raw bytes of a buffer as samples between -1 and 1.

export function bufferDataToFloat32Frames(data, encoding) {
  if (!data) {
    return null;
  }
  const isBuffer = data instanceof ArrayBuffer;
  if (!isBuffer && !ArrayBuffer.isView(data)) {
    return null;
  }
  if (encoding === "int16") {
    return isBuffer ? int16ToFloat32Samples(data) : int16ViewToFrames(data);
  }
  return new Float32Array(isBuffer ? data : bytesOf(data));
}

function int16ViewToFrames(data) {
  if (data instanceof Int16Array) {
    return Float32Array.from(data, (sample) => sample / 32768);
  }
  if (data instanceof Float32Array) {
    return new Float32Array(data);
  }
  return int16ToFloat32Samples(bytesOf(data));
}

function bytesOf(view) {
  return view.buffer.slice(view.byteOffset, view.byteOffset + view.byteLength);
}

function int16ToFloat32Samples(buffer) {
  return Float32Array.from(new Int16Array(buffer), (sample) => sample / 32768);
}

export function rmsDbfsFromFloat32(buffer) {
  const frames = new Float32Array(buffer);
  if (!frames.length) {
    return { rms_dbfs: -120, peak_dbfs: -120 };
  }
  let sumSquares = 0;
  let peak = 0;
  for (const sample of frames) {
    sumSquares += sample * sample;
    peak = Math.max(peak, Math.abs(sample));
  }
  const rms = Math.sqrt(sumSquares / frames.length);
  return {
    rms_dbfs: 20 * Math.log10(Math.max(rms, 1e-6)),
    peak_dbfs: 20 * Math.log10(Math.max(peak, 1e-6)),
  };
}

export function describeAudioBufferData(data) {
  if (!data) {
    return "<empty>";
  }
  if (data instanceof ArrayBuffer) {
    return `ArrayBuffer(${data.byteLength})`;
  }
  if (ArrayBuffer.isView(data)) {
    return `${data.constructor?.name || "TypedArray"}(${data.byteLength})`;
  }
  if (typeof data === "object") {
    const byteLength = Number(data.byteLength || data.length || 0);
    return `${data.constructor?.name || "Object"}(${Number.isFinite(byteLength) ? byteLength : "?"})`;
  }
  return typeof data;
}
