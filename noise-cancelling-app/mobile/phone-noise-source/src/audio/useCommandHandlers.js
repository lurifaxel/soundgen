// Obey the Mac's commands: play or stop a tone, switch the mic meter, set the volume.

import { useEffect, useRef, useState } from "react";

import { isMediaVolumeCommand, isPlayToneCommand } from "../commands";
import { PCM_MIC_EXPECTED_NATIVE_MARKER, PCM_MIC_JS_MARKER, getPcmMicRuntimeInfo } from "../mic/pcm_mic_source";
import { useMeterSwitch } from "./useMeterSwitch";
import { useMediaVolume } from "./useMediaVolume";
import { useTonePlayer } from "./useTonePlayer";

export function useCommandHandlers() {
  const [connectionDetail, setConnectionDetail] = useState(
    "Set the Mac server URL and press Connect. Audio primes automatically.",
  );
  const [lastError, setLastError] = useState("");
  const meter = useMeterSwitch(setConnectionDetail);
  const volume = useMediaVolume();
  const pcmRuntimeRef = usePcmRuntimeInfo();
  const tone = useTonePlayer({ setConnectionDetail, setLastError });

  async function obey(command) {
    if (isPlayToneCommand(command)) {
      await tone.play(command);
    } else if (command?.kind === "enable_mic_meter") {
      meter.setFromCommand(true);
    } else if (command?.kind === "disable_mic_meter") {
      meter.setFromCommand(false);
    } else if (isMediaVolumeCommand(command)) {
      await volume.setFromCommand(command);
    } else if (command?.kind === "stop") {
      await tone.stop();
      setConnectionDetail("Received stop command from Mac.");
    }
  }

  // The Prime audio button: after priming, start the tone the Mac is already asking for.
  async function primeByHand(command) {
    const wasPrimed = tone.primedRef.current;
    await tone.prime(false);
    if (!wasPrimed) {
      await tone.play(command);
    }
  }

  // What the heartbeat says about the phone right now.
  function report() {
    return {
      micStatus: meter.statusRef.current,
      mediaVolume: volume.statusRef.current,
      pcmRuntime: pcmRuntimeRef.current,
      audioPrimed: tone.primedRef.current,
      playing: tone.playingRef.current,
    };
  }

  return {
    obey,
    report,
    connectionDetail,
    setConnectionDetail,
    lastError,
    setLastError,
    meter,
    mediaVolumeStatus: volume.status,
    audioPrimed: tone.primed,
    playing: tone.playing,
    primeByHand,
    stopPlayback: tone.stop,
  };
}

function usePcmRuntimeInfo() {
  const infoRef = useRef({
    js_marker: PCM_MIC_JS_MARKER,
    expected_native_marker: PCM_MIC_EXPECTED_NATIVE_MARKER,
    native_marker: null,
    native_available: false,
    error: "pending",
  });
  useEffect(() => {
    let cancelled = false;
    async function load() {
      const info = await getPcmMicRuntimeInfo();
      if (!cancelled) {
        infoRef.current = info;
      }
    }
    void load();
    return () => {
      cancelled = true;
    };
  }, []);
  return infoRef;
}
