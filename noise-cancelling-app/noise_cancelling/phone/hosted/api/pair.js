// The pairing box: it holds one sealed note per room and side for a minute, and hands it out once.
// The phone leaves an offer, the Mac leaves an answer. It never sees sound, and cannot read the notes.

import { getCache } from "@vercel/functions";

const KEEP_SEC = 60;
const MOST_BYTES = 16000;

export default {
  async fetch(request) {
    const query = new URL(request.url).searchParams;
    const room = query.get("room") ?? "";
    const side = query.get("side");
    if (!/^[0-9a-f]{32}$/.test(room) || !["offer", "answer"].includes(side)) return reply(400);
    const cache = getCache({ namespace: "pair" });
    const key = `${room}:${side}`;
    if (request.method === "POST") {
      if (Number(request.headers.get("content-length")) > MOST_BYTES) return reply(413);
      const note = await request.text();
      if (note.length > MOST_BYTES) return reply(413);
      await cache.set(key, note, { ttl: KEEP_SEC });
      return reply(204);
    }
    if (request.method !== "GET") return reply(405);
    const note = await cache.get(key);
    if (!note) return reply(204);
    await cache.delete(key);
    return reply(200, note);
  },
};

function reply(status, body = null) {
  return new Response(body, { status, headers: { "Cache-Control": "no-store" } });
}
