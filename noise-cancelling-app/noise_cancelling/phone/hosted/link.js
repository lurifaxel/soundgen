// How the hosted page reaches the Mac: straight over the local network, on a WebRTC data channel.
//
// The address the Mac shows ends in #k=<secret>, which a browser never sends to a server. The phone leaves an
// offer in the pairing box (api/pair.js) and picks up the Mac's answer, both sealed with that secret, so the box
// can neither read nor forge them. No STUN or TURN server is given: the sound goes straight from phone to Mac,
// or not at all.

const CHUNK = 16000;
const BACKLOG = 256 * 1024; // above this the sound waits, as it does behind a slow HTTP request
const NO_ROUTE = "Couldn't reach your Mac directly. Put the phone on the same Wi-Fi as the Mac, turn off any VPN, "
  + "and check that the Mac is still running. Some guest and office networks don't allow it. Trying again.";
const NO_KEY = "Scan the code your Mac shows to open this page.";

const given = new URLSearchParams(location.hash.slice(1)).get("k");
if (given) localStorage.setItem("phone_key", given); // so that a reload or a bookmark without it still works
const secret = given ?? localStorage.getItem("phone_key");

let channels = null;

const sleep = (ms) => new Promise((resolve) => setTimeout(resolve, ms));
const fromText = (text) => Uint8Array.from(atob(text.replace(/-/g, "+").replace(/_/g, "/")), (c) => c.charCodeAt(0));
const toText = (bytes) => btoa(String.fromCharCode(...bytes));

async function box() {
  const bytes = fromText(secret);
  const hash = new Uint8Array(await crypto.subtle.digest("SHA-256", bytes));
  const room = Array.from(hash.slice(0, 16), (b) => b.toString(16).padStart(2, "0")).join("");
  const key = await crypto.subtle.importKey("raw", bytes, "AES-GCM", false, ["encrypt", "decrypt"]);
  const seal = (side) => ({ name: "AES-GCM", additionalData: new TextEncoder().encode(side) });
  return {
    async leave(side, value) {
      const iv = crypto.getRandomValues(new Uint8Array(12));
      const data = new TextEncoder().encode(JSON.stringify(value));
      const sealed = new Uint8Array(await crypto.subtle.encrypt({ ...seal(side), iv }, key, data));
      const response = await fetch(`/api/pair?room=${room}&side=${side}`,
        { method: "POST", body: toText(new Uint8Array([...iv, ...sealed])) });
      if (!response.ok) throw new Error(`pairing: ${response.status}`);
    },
    async take(side) {
      const response = await fetch(`/api/pair?room=${room}&side=${side}`, { cache: "no-store" });
      if (response.status !== 200) return null;
      const bytes = fromText(await response.text());
      const data = await crypto.subtle.decrypt({ ...seal(side), iv: bytes.slice(0, 12) }, key, bytes.slice(12));
      return JSON.parse(new TextDecoder().decode(data));
    },
  };
}

// A message is its path, a new line and its body, cut into pieces that each say whether they are the last.
function sendOn(channel, path, body) {
  const head = new TextEncoder().encode(`${path}\n`);
  const message = new Uint8Array(head.length + body.byteLength);
  message.set(head);
  message.set(new Uint8Array(body.buffer, body.byteOffset, body.byteLength), head.length);
  for (let at = 0; at < message.length; at += CHUNK) {
    const piece = new Uint8Array(1 + Math.min(CHUNK, message.length - at));
    piece[0] = at + CHUNK >= message.length ? 1 : 0;
    piece.set(message.subarray(at, at + CHUNK), 1);
    channel.send(piece);
  }
}

function receiveOn(channel, onMessage) {
  let pieces = [];
  channel.binaryType = "arraybuffer";
  channel.onmessage = async (event) => {
    const piece = new Uint8Array(event.data);
    pieces.push(piece.subarray(1));
    if (!piece[0]) return;
    const whole = new Blob(pieces);
    pieces = [];
    const text = await whole.text();
    onMessage(text.slice(text.indexOf("\n") + 1));
  };
}

export async function post(path, body) {
  if (channels?.link.readyState !== "open") return null;
  sendOn(channels.link, path, new TextEncoder().encode(JSON.stringify(body)));
  return { ok: true };
}

export async function sendSound(path, block) {
  const channel = channels?.sound;
  if (channel?.readyState !== "open") return;
  sendOn(channel, path, block);
  while (channel.readyState === "open" && channel.bufferedAmount > BACKLOG) await sleep(5);
}

async function connect(pairing, onSnapshot) {
  const peer = new RTCPeerConnection({ iceServers: [] });
  const link = peer.createDataChannel("link");
  const sound = peer.createDataChannel("sound");
  receiveOn(link, (text) => onSnapshot(JSON.parse(text)));
  try {
    await peer.setLocalDescription(await peer.createOffer());
    const gathered = () => peer.iceGatheringState === "complete";
    for (let waited = 0; !gathered() && waited < 2000; waited += 50) await sleep(50);
    const id = toText(crypto.getRandomValues(new Uint8Array(9)));
    await pairing.leave("offer", { id, sdp: peer.localDescription.sdp });
    let answer = null;
    for (let waited = 0; answer?.id !== id; waited += 700) {
      if (waited > 15000) throw new Error("no answer from the Mac");
      await sleep(700);
      answer = await pairing.take("answer");
    }
    await peer.setRemoteDescription({ type: "answer", sdp: answer.sdp });
    for (let waited = 0; link.readyState !== "open" || sound.readyState !== "open"; waited += 50) {
      if (waited > 10000 || peer.connectionState === "failed") throw new Error("no direct route");
      await sleep(50);
    }
  } catch (error) {
    peer.close();
    throw error;
  }
  return { peer, link, sound };
}

export async function follow(onSnapshot, onStatus) {
  if (!secret) return onStatus("not connected", NO_KEY);
  const pairing = await box();
  for (;;) {
    onStatus("connecting");
    try {
      channels = await connect(pairing, onSnapshot);
      onStatus("connected");
      const { peer, link } = channels;
      while (link.readyState === "open" && !["failed", "closed"].includes(peer.connectionState)) await sleep(500);
      peer.close();
      onStatus("lost, trying again");
    } catch (error) {
      console.log(`not connected: ${error.message}`);
      onStatus("lost, trying again", NO_ROUTE);
      await sleep(3000);
    }
  }
}
