// The phone half of the canceller. The Mac decides everything; this screen follows its commands.
//
//   1. Follow the Mac server's commands          src/server/useServerConnection.js
//   2. Play or stop the test tone, set volume    src/audio/
//   3. Listen, and send back what is heard       src/mic/useMicMeter.js
//   4. Show what is going on                     src/screen/

import { SafeAreaView, ScrollView, StatusBar, Text, View } from "react-native";

import { useCommandHandlers } from "./src/audio/useCommandHandlers";
import { useServerConnection } from "./src/server/useServerConnection";
import { CommandCard } from "./src/screen/CommandCard";
import { ServerCard } from "./src/screen/ServerCard";
import { StateCard } from "./src/screen/StateCard";
import { styles } from "./src/screen/styles";

export default function App() {
  const phone = useCommandHandlers();
  const server = useServerConnection(phone);

  return (
    <SafeAreaView style={styles.safeArea}>
      <StatusBar barStyle="light-content" />
      <ScrollView contentContainerStyle={styles.container} keyboardShouldPersistTaps="handled">
        <View style={styles.hero}>
          <Text style={styles.kicker}>PHONE NOISE SOURCE</Text>
          <Text style={styles.title}>Remote tone source for the Mac benchmark</Text>
          <Text style={styles.subtitle}>
            Keep this app on the phone. The Mac tells it when to play a tone, then records the mic and saves the run artifacts.
          </Text>
        </View>
        <ServerCard phone={phone} server={server} />
        <CommandCard command={server.currentState?.current_command || null} changedAt={server.lastCommandChangeAt} />
        <StateCard phone={phone} server={server} />
      </ScrollView>
    </SafeAreaView>
  );
}
