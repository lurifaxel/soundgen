// Keeps tone phase comparable between analysis windows by referring it to one
// running sample count instead of to the start of each window.

// Take every `factor`-th frame, carrying the position over to the next buffer so
// the spacing stays exact even when a buffer length is not a multiple of `factor`.
export function decimate(frames, factor, offset) {
  const samples = [];
  let index = offset;
  for (; index < frames.length; index += factor) {
    samples.push(Number(frames[index]));
  }
  return { samples, nextOffset: index - frames.length };
}

// Convert a phase measured from the start of a window into the phase at sample 0.
export function referencePhaseDeg(phaseDeg, frequencyHz, windowStartSample, sampleRate) {
  const cycles = (frequencyHz * windowStartSample) / sampleRate;
  const phase = phaseDeg - 360 * (cycles % 1);
  return ((phase % 360) + 360) % 360;
}
