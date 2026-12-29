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

// A real microphone never gives this many samples in a row that are exactly zero (1.3 ms at 48 kHz). Browsers do, where
// they lost sound: the stretch is filled with silence, and a reading of it would be wrong.
export const ZERO_RUN = 64;

export function lostSound() {
  let run = 0;
  return (frames) => {
    let lost = false;
    for (const value of frames) {
      run = value === 0 ? run + 1 : 0;
      if (run >= ZERO_RUN) lost = true;
    }
    return lost;
  };
}

// Safari (WebKit) keeps its capture buffer near 50 ms by playing the microphone 5% faster or slower for about a
// second: it keeps every sample count, so only the sound shows it. A steady tone then turns at one of these shares of
// its pitch for several short blocks on end.
const CAUGHT_UP = [1 / 0.95 - 1, 1 / 1.05 - 1];
const BLOCK_SEC = 0.05;
export const SPEED_BLOCKS = 4;

export function playedAtAnotherSpeed(samples, sampleRate, frequency) {
  const length = Math.round(sampleRate * BLOCK_SEC);
  if (samples.length < SPEED_BLOCKS * length) return false;
  const first = samples.length - SPEED_BLOCKS * length;
  const blocks = Array.from({ length: SPEED_BLOCKS }, (_, k) => {
    let real = 0;
    let imag = 0;
    for (let i = k * length; i < (k + 1) * length; i += 1) {
      const angle = (2 * Math.PI * frequency * i) / sampleRate;
      const window = 0.5 - 0.5 * Math.cos((2 * Math.PI * ((i % length) + 0.5)) / length);
      real += samples[first + i] * window * Math.cos(angle);
      imag -= samples[first + i] * window * Math.sin(angle);
    }
    return { size: Math.hypot(real, imag), angle: Math.atan2(imag, real) };
  });
  const sizes = blocks.map((block) => block.size);
  if (!(Math.min(...sizes) > 0.7 * Math.max(...sizes))) return false; // no steady tone to tell by
  const turns = blocks.slice(1).map((block, k) => block.angle - blocks[k].angle);
  const off = (turn, share) => Math.abs(Math.atan2(Math.sin(turn - share), Math.cos(turn - share)));
  const whole = 2 * Math.PI * frequency * (length / sampleRate);
  return CAUGHT_UP.some((share) => turns.every((turn) => off(turn, whole * share) < whole * 0.015));
}
