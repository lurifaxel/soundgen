// Where the Mac is, and whether we are connected to it.

import { Pressable, Text, TextInput, View } from "react-native";

import { styles } from "./styles";

export function ServerCard({ phone, server }) {
  const { meter } = phone;
  return (
    <View style={styles.card}>
      <Text style={styles.cardLabel}>Mac server URL</Text>
      <TextInput
        value={server.serverInput}
        onChangeText={server.setServerInput}
        autoCapitalize="none"
        autoCorrect={false}
        placeholder="http://127.0.0.1:8765"
        placeholderTextColor="#6b7d75"
        style={styles.input}
      />
      <View style={styles.row}>
        <Pressable onPress={server.connect} style={pressable(styles.button)}>
          <Text style={styles.buttonText}>Connect</Text>
        </Pressable>
        <Pressable
          onPress={() => {
            void phone.primeByHand(server.currentState?.current_command).catch(() => {});
          }}
          style={pressable(styles.secondaryButton)}
        >
          <Text style={styles.secondaryButtonText}>{phone.audioPrimed ? "Audio primed" : "Prime audio"}</Text>
        </Pressable>
      </View>
      <Text style={styles.statusText}>
        {server.connectionState === "connected" ? "Connected" : "Disconnected"} | {phone.playing ? "Playing" : "Idle"}
      </Text>
      <Text style={styles.detailText}>{phone.connectionDetail}</Text>
      {phone.lastError ? <Text style={styles.errorText}>{phone.lastError}</Text> : null}
      <Pressable
        onPress={() => meter.setEnabled((current) => !current)}
        style={pressable(styles.secondaryButton, styles.micToggleButton)}
      >
        <Text style={styles.secondaryButtonText}>{meter.enabled ? "Disable mic meter" : "Enable mic meter"}</Text>
      </Pressable>
      <Text style={styles.detailText}>
        {meter.enabled
          ? "Mic meter is on. The phone mic telemetry is live below."
          : "Mic meter stays off until you enable it for diagnostics."}
      </Text>
    </View>
  );
}

function pressable(base, extra) {
  return ({ pressed }) => [base, pressed && styles.buttonPressed, extra];
}
