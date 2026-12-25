// Each tone's level and angle from the latest window, on one running sample count.
// The same arithmetic as mobile/phone-noise-source/src/mic/tone_clock.js, so that the Mac reads both alike.

export function referencePhaseDeg(phaseDeg, frequencyHz, windowStartSample, sampleRate) {
  const cycles = (frequencyHz * windowStartSample) / sampleRate;
  return (((phaseDeg - 360 * (cycles % 1)) % 360) + 360) % 360;
}

export function toneBank(samples, sampleRate, frequencies, windowStartSample) {
  const count = samples.length;
  let mean = 0;
  for (const sample of samples) mean += sample;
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
    const magnitude = (2 * Math.hypot(real, imag)) / weight;
    const phaseDeg = (Math.atan2(imag, real) * 180) / Math.PI;
    return {
      target_frequency_hz: frequencyHz,
      magnitude_dbfs: 20 * Math.log10(Math.max(magnitude, 1e-9)),
      reference_phase_deg: referencePhaseDeg(phaseDeg, frequencyHz, windowStartSample, sampleRate),
    };
  });
}
