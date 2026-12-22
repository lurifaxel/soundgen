// The test tone: get the phone's audio ready once, then loop what the Mac serves.

import { useEffect, useRef, useState } from "react";
import { setAudioModeAsync, useAudioPlayer } from "expo-audio";

import { isPlayToneCommand } from "../commands";

export function useTonePlayer({ setConnectionDetail, setLastError }) {
  const [primed, setPrimed] = useState(false);
  const [playing, setPlaying] = useState(false);
  const player = useAudioPlayer(null);
  const primedRef = useRef(false);
  const primePromiseRef = useRef(null);
  const playingRef = useRef(false);
  const commandIdRef = useRef(null);

  async function stop() {
    commandIdRef.current = null;
    playingRef.current = false;
    setPlaying(false);
    player.loop = false;
    player.pause();
  }

  async function play(command) {
    if (!isPlayToneCommand(command) || !command.audio_url || !(await readyToPlay())) {
      return;
    }
    if (commandIdRef.current === command.command_id && playingRef.current) {
      return;
    }
    await stop();
    setConnectionDetail(`Loading tone from ${command.audio_url}`);
    player.replace(command.audio_url);
    player.loop = true;
    player.play();
    commandIdRef.current = command.command_id;
    playingRef.current = true;
    setPlaying(true);
    setConnectionDetail(`Playing ${Number(command.frequency_hz).toFixed(1)} Hz tone`);
  }

  async function readyToPlay() {
    if (primedRef.current) {
      return true;
    }
    try {
      await prime(true);
      return true;
    } catch {
      setConnectionDetail("Audio is not primed yet. Tap Prime Audio once, then the Mac can drive playback.");
      return false;
    }
  }

  // Set the audio mode once; calls made meanwhile share the same attempt.
  async function prime(auto = false) {
    if (primedRef.current) {
      return;
    }
    primePromiseRef.current = primePromiseRef.current || primeNow(auto);
    return primePromiseRef.current;
  }

  async function primeNow(auto) {
    try {
      setConnectionDetail(auto ? "Priming audio automatically..." : "Priming audio...");
      await setAudioModeAsync({
        allowsRecording: true,
        playsInSilentMode: true,
        shouldPlayInBackground: false,
        interruptionMode: "doNotMix",
      });
      primedRef.current = true;
      setPrimed(true);
      const done = auto ? "Audio primed automatically." : "Audio primed.";
      setConnectionDetail(`${done} Leave this screen open while the Mac runs a measurement.`);
    } catch (error) {
      setLastError(String(error?.message || error));
      const failed = auto ? "Auto-priming audio failed." : "Audio priming failed.";
      setConnectionDetail(`${failed} Tap Prime audio to try again.`);
      throw error;
    } finally {
      primePromiseRef.current = null;
    }
  }

  useEffect(() => {
    void prime(true).catch(() => {});
  }, []);

  return { primed, playing, primedRef, playingRef, play, stop, prime };
}
