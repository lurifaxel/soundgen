// What the phone and server are up to, including the live mic meter.

import { ActivityIndicator, Text, View } from "react-native";

import { micMeterSettings } from "../commands";
import { MicMeterPanel } from "./MicMeterPanel";
import { formatTimestamp } from "./format";
import { styles } from "./styles";

export function StateCard({ phone, server }) {
  const { currentState, serverUrl } = server;
  const { meter } = phone;
  return (
    <View style={styles.card}>
      <View style={styles.rowBetween}>
        <Text style={styles.cardLabel}>Phone state</Text>
        {server.connectionState === "connected" ? <ActivityIndicator color="#f4a261" /> : null}
      </View>
      <Text style={styles.commandLine}>Revision: {String(currentState?.revision ?? 0)}</Text>
      <Text style={styles.commandLine}>Command count: {String(currentState?.command_count ?? 0)}</Text>
      <Text style={styles.commandLine}>Last sync: {formatTimestamp(server.lastStateRefreshAt)}</Text>
      <Text style={styles.commandLine}>Server base URL: {String(currentState?.base_url || serverUrl)}</Text>
      <Text style={styles.commandLine}>
        Command log file: {String(currentState?.command_log_file || "phone_command_log.jsonl")}
      </Text>
      <Text style={styles.commandLine}>Media volume: {describeVolume(phone.mediaVolumeStatus)}</Text>
      <Text style={styles.commandLine}>Mic meter: {meter.status.detail}</Text>
      {meter.enabled ? (
        <MicMeterPanel
          onStatus={meter.setStatus}
          serverUrl={serverUrl}
          {...micMeterSettings(currentState?.current_command)}
        />
      ) : null}
    </View>
  );
}

function describeVolume(volume) {
  if (!volume.ok) {
    return volume.detail;
  }
  const final = String(volume.final_volume ?? "<none>");
  const target = String(volume.target_volume ?? "<none>");
  return `${final} / ${target} (${volume.method || "unknown"})`;
}
