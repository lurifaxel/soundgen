// Find levels and phases of tones in a block of samples.

const LOW_FREQ_MIN_HZ = 40;
const LOW_FREQ_MAX_HZ = 260;
const LOW_FREQ_STEP_HZ = 5;
const LOW_FREQ_BANDS = [
  { name: "40-80", low_hz: 40, high_hz: 80 },
  { name: "80-120", low_hz: 80, high_hz: 120 },
  { name: "120-180", low_hz: 120, high_hz: 180 },
  { name: "180-260", low_hz: 180, high_hz: 260 },
];
const NEIGHBOR_OFFSETS_HZ = [-20, -15, -10, -5, 0, 5, 10, 15, 20];

// One target frequency, and how far it stands above its neighbours.
export function estimateToneTelemetry(samples, sampleRate, frequencyHz) {
  const exact = estimateToneCandidate(samples, sampleRate, frequencyHz);
  if (!exact) {
    return null;
  }
  const candidates = NEIGHBOR_OFFSETS_HZ.map((offset) =>
    offset === 0 ? exact : estimateToneCandidate(samples, sampleRate, Math.max(1, frequencyHz + offset)),
  ).filter(Boolean);
  const ranked = loudestFirst(candidates);
  const bestSide = ranked.find((candidate) => Math.abs(candidate.frequency_hz - exact.frequency_hz) > 1e-9);
  return {
    frequency_hz: exact.frequency_hz,
    target_frequency_hz: frequencyHz,
    magnitude_dbfs: exact.magnitude_dbfs,
    phase_deg: exact.phase_deg,
    confidence_db: exact.magnitude_dbfs - (bestSide ? bestSide.magnitude_dbfs : exact.magnitude_dbfs),
    window_sec: samples.length / sampleRate,
    top_candidates: topCandidates(ranked, 5),
    clipping: clipping(samples),
  };
}

// The strongest low frequency, and the level in each band.
export function estimateLowFrequencyTelemetry(samples, sampleRate) {
  if (!samples.length || !sampleRate) {
    return null;
  }
  const mean = average(samples);
  const candidates = [];
  for (let frequency = LOW_FREQ_MIN_HZ; frequency <= LOW_FREQ_MAX_HZ; frequency += LOW_FREQ_STEP_HZ) {
    candidates.push(measureFrequency(samples, sampleRate, frequency, mean));
  }
  const ranked = loudestFirst(candidates);
  const silent = { frequency_hz: 0, magnitude_dbfs: -120 };
  const [best = silent, second = silent] = ranked;
  return {
    frequency_hz: best.frequency_hz,
    magnitude_dbfs: best.magnitude_dbfs,
    phase_deg: best.phase_deg,
    confidence_db: best.magnitude_dbfs - second.magnitude_dbfs,
    min_hz: LOW_FREQ_MIN_HZ,
    max_hz: LOW_FREQ_MAX_HZ,
    step_hz: LOW_FREQ_STEP_HZ,
    window_sec: samples.length / sampleRate,
    top_candidates: topCandidates(ranked, 3),
    band_levels: LOW_FREQ_BANDS.map((band) => bandLevel(candidates, band)),
    clipping: clipping(samples),
  };
}

// Whether the last few readings agree with each other.
export function computeStability(history) {
  if (!history.length) {
    return null;
  }
  if (history.length < 3) {
    return { ok: false, stability_score: 0, frequency_span_hz: null, magnitude_span_db: null,
      sample_count: history.length };
  }
  const frequency_span_hz = span(history.map((entry) => entry.frequency_hz));
  const magnitude_span_db = span(history.map((entry) => entry.magnitude_dbfs));
  const stability_score = Math.max(0, Math.min(1, 1 - frequency_span_hz / 20 - magnitude_span_db / 6));
  return {
    ok: stability_score >= 0.5,
    stability_score,
    frequency_span_hz,
    magnitude_span_db,
    sample_count: history.length,
  };
}

function estimateToneCandidate(samples, sampleRate, frequencyHz) {
  if (!samples.length || !sampleRate || !Number.isFinite(frequencyHz) || frequencyHz <= 0) {
    return null;
  }
  const { frequency_hz, magnitude_dbfs, phase_deg } = measureFrequency(samples, sampleRate, frequencyHz,
    average(samples));
  return { frequency_hz, magnitude_dbfs, phase_deg };
}

// A Hann-windowed Fourier transform at a single frequency.
function measureFrequency(samples, sampleRate, frequency, mean) {
  let real = 0;
  let imag = 0;
  const angularStep = (2 * Math.PI * frequency) / sampleRate;
  for (let index = 0; index < samples.length; index += 1) {
    const window = 0.5 - 0.5 * Math.cos((2 * Math.PI * index) / Math.max(1, samples.length - 1));
    const value = (samples[index] - mean) * window;
    const angle = angularStep * index;
    real += value * Math.cos(angle);
    imag -= value * Math.sin(angle);
  }
  const magnitude = (2 * Math.sqrt(real * real + imag * imag)) / samples.length;
  return {
    frequency_hz: frequency,
    magnitude,
    magnitude_dbfs: 20 * Math.log10(Math.max(magnitude, 1e-6)),
    phase_deg: ((Math.atan2(imag, real) * 180) / Math.PI + 360) % 360,
  };
}

function bandLevel(candidates, band) {
  const inBand = candidates.filter((c) => c.frequency_hz >= band.low_hz && c.frequency_hz <= band.high_hz);
  const best = loudestFirst(inBand)[0] || null;
  return {
    name: band.name,
    low_hz: band.low_hz,
    high_hz: band.high_hz,
    magnitude_dbfs: best ? best.magnitude_dbfs : -120,
    frequency_hz: best ? best.frequency_hz : null,
    phase_deg: best ? best.phase_deg : null,
  };
}

function clipping(samples) {
  const peak = Math.max(...samples.map((sample) => Math.abs(sample)));
  return { detected: peak >= 0.98, peak_ratio: peak, peak_dbfs: 20 * Math.log10(Math.max(peak, 1e-6)) };
}

function loudestFirst(candidates) {
  return [...candidates].sort((a, b) => b.magnitude_dbfs - a.magnitude_dbfs);
}

function topCandidates(ranked, count) {
  return ranked.slice(0, count).map(({ frequency_hz, magnitude_dbfs }) => ({ frequency_hz, magnitude_dbfs }));
}

function average(samples) {
  return samples.reduce((sum, sample) => sum + sample, 0) / samples.length;
}

function span(values) {
  return Math.max(...values) - Math.min(...values);
}
