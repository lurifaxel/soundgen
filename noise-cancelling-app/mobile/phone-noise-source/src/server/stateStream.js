// Listen for the server's pushed snapshots, and poll instead if that is not possible.

export function openStateStream(url, { onState, poll }) {
  let closed = false;
  let source = null;
  let pollTimer = null;
  let backoffMs = 1000;

  function pollEvery(delayMs) {
    pollTimer = setInterval(async () => {
      if (closed) {
        return;
      }
      if (await poll()) {
        backoffMs = Math.min(backoffMs * 2, 10000);
      }
    }, delayMs);
  }

  function takeSnapshot(event) {
    if (closed) {
      return;
    }
    try {
      onState(JSON.parse(event.data));
      backoffMs = 1000;
    } catch (error) {
      console.log(`[state-stream] bad snapshot: ${String(error?.message || error)}`);
    }
  }

  function fallBack() {
    if (closed || !source) {
      return;
    }
    console.log("[state-stream] error, falling back to polling");
    closeSource();
    pollEvery(Math.max(backoffMs, 1000));
  }

  function closeSource() {
    try {
      source?.close();
    } catch {
      // already closed
    }
    source = null;
  }

  try {
    source = new EventSource(`${url}/api/state-stream`);
    source.addEventListener("snapshot", takeSnapshot);
    source.onerror = fallBack;
  } catch {
    pollEvery(1000); // no EventSource here
  }

  return {
    close() {
      closed = true;
      closeSource();
      clearInterval(pollTimer);
    },
  };
}
