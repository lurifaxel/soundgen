// How the page reaches the Mac when the Mac itself serves it: plain HTTPS calls to where the page came from.
// The hosted page puts noise_cancelling/phone/hosted/link.js in this file's place; app.js cannot tell them apart.

export async function post(path, body) {
  try {
    const response = await fetch(path, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(body),
    });
    return response.ok ? await response.json() : null;
  } catch {
    return null; // the next one comes in a moment
  }
}

export function sendSound(path, block) {
  return fetch(path, { method: "POST", body: block }).catch(() => null); // a lost block shows as a jump in the numbers
}

export function follow(onSnapshot, onStatus) {
  const stream = new EventSource("/api/state-stream");
  stream.addEventListener("snapshot", (event) => {
    onStatus("connected");
    onSnapshot(JSON.parse(event.data));
  });
  stream.onerror = () => onStatus("lost, trying again");
}
