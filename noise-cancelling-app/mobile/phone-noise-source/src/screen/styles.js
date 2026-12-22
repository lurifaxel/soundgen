import { StyleSheet } from "react-native";

export const styles = StyleSheet.create({
  safeArea: {
    flex: 1,
    backgroundColor: "#09140f",
  },
  container: {
    padding: 20,
    gap: 16,
    backgroundColor: "#09140f",
  },
  hero: {
    paddingVertical: 12,
    gap: 8,
  },
  kicker: {
    color: "#7fa99b",
    fontSize: 12,
    letterSpacing: 2,
    fontWeight: "700",
  },
  title: {
    color: "#f4f1e8",
    fontSize: 34,
    lineHeight: 38,
    fontWeight: "800",
  },
  subtitle: {
    color: "#a7b8b0",
    fontSize: 16,
    lineHeight: 22,
  },
  card: {
    backgroundColor: "#102019",
    borderWidth: 1,
    borderColor: "#20362d",
    borderRadius: 20,
    padding: 16,
    gap: 10,
  },
  cardLabel: {
    color: "#f4a261",
    fontSize: 12,
    letterSpacing: 1.6,
    fontWeight: "700",
    textTransform: "uppercase",
  },
  input: {
    backgroundColor: "#f3eee2",
    color: "#102019",
    borderRadius: 14,
    paddingHorizontal: 14,
    paddingVertical: 12,
    fontSize: 15,
  },
  row: {
    flexDirection: "row",
    gap: 10,
  },
  rowBetween: {
    flexDirection: "row",
    alignItems: "center",
    justifyContent: "space-between",
  },
  button: {
    flex: 1,
    alignItems: "center",
    justifyContent: "center",
    backgroundColor: "#f4a261",
    borderRadius: 14,
    paddingVertical: 12,
  },
  secondaryButton: {
    flex: 1,
    alignItems: "center",
    justifyContent: "center",
    backgroundColor: "#1f3a30",
    borderRadius: 14,
    paddingVertical: 12,
    borderWidth: 1,
    borderColor: "#325346",
  },
  buttonPressed: {
    opacity: 0.8,
    transform: [{ scale: 0.99 }],
  },
  buttonText: {
    color: "#102019",
    fontSize: 15,
    fontWeight: "800",
  },
  secondaryButtonText: {
    color: "#f4f1e8",
    fontSize: 15,
    fontWeight: "700",
  },
  micToggleButton: {
    alignSelf: "flex-start",
  },
  micMeterPanel: {
    marginTop: 6,
    gap: 8,
  },
  statusText: {
    color: "#d2dfd9",
    fontSize: 14,
    fontWeight: "700",
  },
  detailText: {
    color: "#a7b8b0",
    fontSize: 14,
    lineHeight: 20,
  },
  errorText: {
    color: "#ff9f9f",
    fontSize: 13,
    lineHeight: 18,
  },
  commandTitle: {
    color: "#f4f1e8",
    fontSize: 20,
    fontWeight: "800",
  },
  commandLine: {
    color: "#d5e0db",
    fontSize: 14,
    lineHeight: 20,
  },
});
