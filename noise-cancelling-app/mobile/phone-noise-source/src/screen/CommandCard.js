// The last thing the Mac asked for.

import { Text, View } from "react-native";

import { isMediaVolumeCommand, isPlayToneCommand } from "../commands";
import { formatTimestamp } from "./format";
import { styles } from "./styles";

export function CommandCard({ command, changedAt }) {
  return (
    <View style={styles.card}>
      <Text style={styles.cardLabel}>Current command</Text>
      {command ? (
        <>
          <Text style={styles.commandTitle}>{command.kind}</Text>
          <Text style={styles.commandLine}>Command id: {command.command_id}</Text>
          {isPlayToneCommand(command) ? <ToneDetails command={command} /> : null}
          {isMediaVolumeCommand(command) ? <VolumeDetails command={command} /> : null}
          <Text style={styles.commandLine}>Last command change: {formatTimestamp(changedAt)}</Text>
        </>
      ) : (
        <Text style={styles.detailText}>Waiting for the first command from the Mac.</Text>
      )}
    </View>
  );
}

function ToneDetails({ command }) {
  return (
    <>
      <Text style={styles.commandLine}>Tone: {Number(command.frequency_hz || 0).toFixed(1)} Hz</Text>
      <Text style={styles.commandLine}>Amplitude: {Number(command.amplitude || 0).toFixed(2)}</Text>
      <Text style={styles.commandLine}>Audio URL: {command.audio_url || "<none>"}</Text>
    </>
  );
}

function VolumeDetails({ command }) {
  return (
    <>
      <Text style={styles.commandLine}>Stream: {command.stream || "STREAM_MUSIC"}</Text>
      <Text style={styles.commandLine}>Steps from min: {String(command.steps_from_min ?? 0)}</Text>
      <Text style={styles.commandLine}>Settle: {String(command.settle_ms ?? 0)} ms</Text>
    </>
  );
}
