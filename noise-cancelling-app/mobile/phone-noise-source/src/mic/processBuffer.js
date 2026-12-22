// One microphone buffer in, one status out.
//
//   1. Convert it to samples and add them to the last second of audio
//   2. Measure: low frequencies, the tones being cancelled, the target tone
//   3. Add it to a raw recording, if one is armed
//   4. Publish the status

import { bufferDataToFloat32Frames, describeAudioBufferData, rmsDbfsFromFloat32 } from "./samples";
import { updateLowFrequency, updateTargetTone, updateToneBank } from "./telemetry";
import { appendToCapture } from "./rawCapture";
import { liveStatus } from "./statuses";
import { decimate } from "./tone_clock";

const DECIMATION = 6;
const WINDOW_SEC = 1.0;
const SCREEN_UPDATE_MS = 250;

export function processBuffer(session, buffer, settings) {
  session.bufferCount += 1;
  const sampleRate = Number(buffer.sampleRate || 48000);
  const frames = readFrames(session.bufferCount, buffer.data, sampleRate);
  if (!frames) {
    return;
  }
  const levels = rmsDbfsFromFloat32(frames);
  const analysisRate = sampleRate / DECIMATION;
  keepSamples(session, frames, settings.audioSource, analysisRate);

  const measured = {
    lowFrequency: updateLowFrequency(session, analysisRate),
    toneBank: updateToneBank(session, analysisRate, settings),
    targetTone: updateTargetTone(session, analysisRate, Number(settings.targetToneFrequencyHz)),
  };
  appendToCapture(session, frames, settings);

  const status = liveStatus(session, { levels, sampleRate, micConfig: settings.micConfig, ...measured });
  if (Date.now() - session.lastScreenUpdateMs > SCREEN_UPDATE_MS) {
    session.lastScreenUpdateMs = Date.now();
    settings.publish(status);
  } else {
    session.status = status;
  }
}

function readFrames(event, data, sampleRate) {
  const description = describeAudioBufferData(data);
  let frames;
  try {
    frames = bufferDataToFloat32Frames(data, "int16");
  } catch (error) {
    console.log(`[mic-buffer] event=${event} parse_error=${String(error?.message || error)} data=${description}`);
    return null;
  }
  if (!frames || !frames.length) {
    console.log(`[mic-buffer] event=${event} frames=0 sample_rate=${sampleRate} data=${description}`);
    return null;
  }
  if (event <= 5 || event % 50 === 0) {
    console.log(`[mic-buffer] event=${event} frames=${frames.length} sample_rate=${sampleRate} data=${description}`);
  }
  return frames;
}

function keepSamples({ clock, samples }, frames, audioSource, analysisRate) {
  if (clock.id === null || clock.source !== audioSource) {
    clock.id = `${Date.now()}`;
    clock.source = audioSource;
    clock.total = 0;
    clock.offset = 0;
    samples.length = 0;
  }
  const decimated = decimate(frames, DECIMATION, clock.offset);
  clock.offset = decimated.nextOffset;
  clock.total += decimated.samples.length;
  for (const sample of decimated.samples) {
    samples.push(sample);
  }
  const maxSamples = Math.floor(analysisRate * WINDOW_SEC);
  if (samples.length > maxSamples) {
    samples.splice(0, samples.length - maxSamples);
  }
}
