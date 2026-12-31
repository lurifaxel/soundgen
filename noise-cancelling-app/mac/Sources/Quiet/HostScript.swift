// The answering half of the pairing, run by `PhoneLink`: it takes the phone's sealed offer from the site's box,
// leaves a sealed answer, and hands what arrives to the app. No STUN or TURN, and only local addresses.

let hostScript = #"""
const CHUNK = 16000, MOST_BYTES = 40e6, WAITING_MS = 1000, CONNECTED_MS = 5000;
const sleep = (ms) => new Promise((resolve) => setTimeout(resolve, ms));
const fromText = (text) => Uint8Array.from(atob(text.replace(/-/g, "+").replace(/_/g, "/")), (c) => c.charCodeAt(0));
const toText = (bytes) => {
  let text = "";
  for (let at = 0; at < bytes.length; at += 32768) text += String.fromCharCode(...bytes.subarray(at, at + 32768));
  return btoa(text);
};
const tell = (path, body) => webkit.messageHandlers.mac.postMessage({ path, body: toText(body) });
const note = (words) => tell("/link/note", new TextEncoder().encode(words));

let peer = null, link = null, snapshot = null;

function push(next) {
  snapshot = next ?? snapshot;
  if (!snapshot || link?.readyState !== "open") return;
  const message = new TextEncoder().encode(`snapshot\n${snapshot}`);
  for (let at = 0; at < message.length; at += CHUNK) {
    const piece = new Uint8Array(1 + Math.min(CHUNK, message.length - at));
    piece[0] = at + CHUNK >= message.length ? 1 : 0;
    piece.set(message.subarray(at, at + CHUNK), 1);
    link.send(piece);
  }
}

function take(channel) {
  if (channel.label === "link") link = channel;
  let pieces = [], size = 0;
  channel.binaryType = "arraybuffer";
  channel.onopen = () => push();
  channel.onmessage = (event) => {
    const piece = new Uint8Array(event.data);
    pieces.push(piece.subarray(1));
    size += piece.length - 1;
    if (size > MOST_BYTES) [pieces, size] = [[], 0];
    if (!piece[0]) return;
    const whole = new Uint8Array(size);
    let at = 0;
    for (const one of pieces) [at] = [at + one.length, whole.set(one, at)];
    [pieces, size] = [[], 0];
    const end = whole.indexOf(10);
    if (end > 0) tell(new TextDecoder().decode(whole.subarray(0, end)), whole.subarray(end + 1));
  };
}

const local = (host) => host.endsWith(".local")
  || /^(10\.|127\.|192\.168\.|169\.254\.|172\.(1[6-9]|2\d|3[01])\.|f[cd]|fe80|::1$)/i.test(host);
const localOnly = (sdp) => sdp.split(/\r?\n/).filter((line) => line
  && (!line.startsWith("a=candidate:") || local(line.split(" ")[4]))).join("\r\n") + "\r\n";

async function answer(offer) {
  peer?.close();
  link = null;
  peer = new RTCPeerConnection({ iceServers: [] });
  peer.ondatachannel = (event) => take(event.channel);
  peer.onconnectionstatechange = () => note(`the phone: ${peer.connectionState}`);
  await peer.setRemoteDescription({ type: "offer", sdp: localOnly(offer.sdp) });
  await peer.setLocalDescription(await peer.createAnswer());
  for (let waited = 0; peer.iceGatheringState !== "complete" && waited < 2000; waited += 50) await sleep(50);
  return { id: offer.id, sdp: localOnly(peer.localDescription.sdp) };
}

async function main() {
  const bytes = fromText(SECRET);
  const hash = new Uint8Array(await crypto.subtle.digest("SHA-256", bytes));
  const room = Array.from(hash.slice(0, 16), (b) => b.toString(16).padStart(2, "0")).join("");
  const key = await crypto.subtle.importKey("raw", bytes, "AES-GCM", false, ["encrypt", "decrypt"]);
  const seal = (side, iv) => ({ name: "AES-GCM", iv, additionalData: new TextEncoder().encode(side) });
  const box = (side) => `/api/pair?room=${room}&side=${side}`;
  let failing = false;
  note("waiting for the phone");
  for (;;) {
    try {
      const response = await fetch(box("offer"), { cache: "no-store" });
      if (response.status === 200) {
        const sealed = fromText(await response.text());
        const plain = await crypto.subtle.decrypt(seal("offer", sealed.slice(0, 12)), key, sealed.slice(12));
        const reply = await answer(JSON.parse(new TextDecoder().decode(plain)));
        const iv = crypto.getRandomValues(new Uint8Array(12));
        const data = new TextEncoder().encode(JSON.stringify(reply));
        const closed = new Uint8Array(await crypto.subtle.encrypt(seal("answer", iv), key, data));
        await fetch(box("answer"), { method: "POST", body: toText(new Uint8Array([...iv, ...closed])) });
      }
      failing = false;
    } catch (error) {
      if (!failing) note(`pairing failed: ${error.message || error}`); // said once, not every second
      failing = true;
    }
    await sleep(peer?.connectionState === "connected" ? CONNECTED_MS : WAITING_MS);
  }
}
main().catch((error) => note(`the link cannot start: ${error.message || error}`));
"""#
