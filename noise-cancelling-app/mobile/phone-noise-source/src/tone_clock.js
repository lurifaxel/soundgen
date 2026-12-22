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

// Hann-windowed phasor of each requested tone, all from the same window and clock.
// The window keeps a loud tone from leaking into the reading of a quieter neighbour.
export function toneBank(samples, sampleRate, frequencies, windowStartSample) {
  const count = samples.length;
  if (!count || !sampleRate) {
    return [];
  }
  let mean = 0;
  for (const sample of samples) {
    mean += sample;
  }
  mean /= count;
  return frequencies.map((frequencyHz) => {
    let real = 0;
    let imag = 0;
    let weight = 0;
    for (let index = 0; index < count; index += 1) {
      const window = 0.5 - 0.5 * Math.cos((2 * Math.PI * index) / (count - 1));
      const angle = (2 * Math.PI * frequencyHz * index) / sampleRate;
      const value = (samples[index] - mean) * window;
      real += value * Math.cos(angle);
      imag -= value * Math.sin(angle);
      weight += window;
    }
    const magnitude = (2 * Math.sqrt(real * real + imag * imag)) / weight;
    const phaseDeg = (Math.atan2(imag, real) * 180) / Math.PI;
    return {
      target_frequency_hz: frequencyHz,
      magnitude_dbfs: 20 * Math.log10(Math.max(magnitude, 1e-9)),
      reference_phase_deg: referencePhaseDeg(phaseDeg, frequencyHz, windowStartSample, sampleRate),
    };
  });
}
