// The live readings, shown while the mic meter is on.

import { Text, View } from "react-native";

import { useMicMeter } from "../mic/useMicMeter";
import { styles } from "./styles";

export function MicMeterPanel(settings) {
  const { status, starting, streaming } = useMicMeter(settings);
  const activity = streaming ? "streaming" : "idle";
  return (
    <View style={styles.micMeterPanel}>
      <View style={styles.rowBetween}>
        <Text style={styles.commandLine}>Mic meter: {status.detail}</Text>
        <Text style={styles.commandLine}>{starting ? "starting" : activity}</Text>
      </View>
      <Text style={styles.commandLine}>Low freq: {describeLowFrequency(status.low_frequency_estimate)}</Text>
      <Text style={styles.commandLine}>Phone reference tone: {describeTargetTone(status.target_tone_estimate)}</Text>
      <Text style={styles.commandLine}>Raw capture: {describeCapture(status.raw_audio_capture)}</Text>
      <Text style={styles.commandLine}>
        Mic stream: {status.ok ? "streaming" : "stopped"} | Source: {settings.micConfig?.audio_source || "default"}
      </Text>
    </View>
  );
}

function describeLowFrequency(estimate) {
  if (!estimate) {
    return "<warming>";
  }
  return `${estimate.frequency_hz.toFixed(0)} Hz, ${level(estimate)}`;
}

function describeTargetTone(estimate) {
  if (!estimate) {
    return "<idle>";
  }
  return `${estimate.target_frequency_hz.toFixed(0)} Hz target, ${level(estimate)}`;
}

function level(estimate) {
  return `${estimate.magnitude_dbfs.toFixed(1)} dBFS, confidence ${estimate.confidence_db.toFixed(1)} dB`;
}

function describeCapture(capture) {
  if (!capture) {
    return "<idle>";
  }
  const { capture_id, sample_count, target_sample_count } = capture;
  return `${capture_id} ${sample_count}/${target_sample_count} ${captureStage(capture)}`;
}

function captureStage({ uploaded, uploading, error }) {
  if (uploaded) {
    return "uploaded";
  }
  if (uploading) {
    return "uploading";
  }
  return error ? "error" : "armed";
}
