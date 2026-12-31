// The hosted phone page as Vercel would serve it, on this machine: public/ and the real api/pair.js.
// Outside Vercel the runtime cache is kept in memory. Prints its address. Used by tests/hosted_browser.py.

import { readFile } from "node:fs/promises";
import { createServer } from "node:http";
import { extname } from "node:path";

const hosted = new URL("../noise_cancelling/phone/hosted/", import.meta.url);
const pair = (await import(new URL("api/pair.js", hosted))).default;
const TYPES = { ".html": "text/html", ".js": "text/javascript" };

const server = createServer(async (request, response) => {
  const url = new URL(request.url, `http://${request.headers.host}`);
  if (url.pathname === "/api/pair") {
    const chunks = [];
    for await (const chunk of request) chunks.push(chunk);
    const body = request.method === "POST" ? Buffer.concat(chunks) : undefined;
    const answer = await pair.fetch(new Request(url, { method: request.method, headers: request.headers, body }));
    response.writeHead(answer.status, Object.fromEntries(answer.headers));
    return response.end(Buffer.from(await answer.arrayBuffer()));
  }
  const name = url.pathname === "/" ? "index.html" : url.pathname.slice(1).replace(/[^\w.-]/g, "");
  try {
    const data = await readFile(new URL(`public/${name}`, hosted));
    response.writeHead(200, { "Content-Type": `${TYPES[extname(name)]}; charset=utf-8` });
    response.end(data);
  } catch {
    response.writeHead(404).end();
  }
});
server.listen(0, "127.0.0.1", () => console.log(`http://127.0.0.1:${server.address().port}`));
