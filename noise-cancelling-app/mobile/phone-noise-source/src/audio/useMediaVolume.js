// Set Android's media volume through the app's own native module.

import { useEffect, useRef, useState } from "react";
import { NativeModules } from "react-native";

import { mediaVolumeStepsFromMin } from "../commands";

const NOT_RUN = {
  ok: false,
  detail: "Media volume calibration not run yet.",
  stream: "STREAM_MUSIC",
  requested_steps_from_min: 0,
  min_volume: null,
  max_volume: null,
  initial_volume: null,
  target_volume: null,
  final_volume: null,
  settle_ms: null,
  method: null,
  method_detail: null,
  command_id: null,
};

export function useMediaVolume() {
  const [status, setStatus] = useState(NOT_RUN);
  const statusRef = useRef(status);

  useEffect(() => {
    statusRef.current = status;
  }, [status]);

  async function setFromCommand(command) {
    const next = await changeVolume(command);
    statusRef.current = next;
    setStatus(next);
    return next;
  }

  return { status, statusRef, setFromCommand };
}

async function changeVolume(command) {
  const native = NativeModules.PhoneMediaVolume;
  if (!native || typeof native.setMediaVolumeStepsFromMin !== "function") {
    return failure(command, "PhoneMediaVolume native module unavailable", "unavailable", null);
  }
  const steps = mediaVolumeStepsFromMin(command);
  const settleMs = Number(command?.settle_ms);
  try {
    const raw = await native.setMediaVolumeStepsFromMin(
      Number.isFinite(steps) ? Math.trunc(steps) : 0,
      Number.isFinite(settleMs) ? Math.trunc(settleMs) : 100,
    );
    const result = normalizeResult(raw) || { ok: false, detail: "native module returned no result" };
    return { ...result, command_id: command?.command_id || result.command_id || null };
  } catch (error) {
    const message = String(error?.message || error);
    return failure(command, message, "error", message);
  }
}

function failure(command, detail, method, methodDetail) {
  return {
    ...NOT_RUN,
    detail,
    requested_steps_from_min: mediaVolumeStepsFromMin(command) ?? 0,
    settle_ms: Number(command?.settle_ms ?? 100),
    method,
    method_detail: methodDetail,
    command_id: command?.command_id || null,
  };
}

function normalizeResult(result) {
  if (!result || typeof result !== "object") {
    return null;
  }
  const text = (key, fallback = "") => String(result[key] || fallback);
  const numbers = ["requested_steps_from_min", "min_volume", "max_volume", "initial_volume",
    "target_volume", "final_volume", "settle_ms"];
  return {
    ok: Boolean(result.ok),
    detail: text("detail"),
    stream: text("stream", "STREAM_MUSIC"),
    ...Object.fromEntries(numbers.map((key) => [key, Number(result[key] ?? 0)])),
    method: text("method"),
    method_detail: text("method_detail"),
    command_id: text("command_id"),
  };
}
