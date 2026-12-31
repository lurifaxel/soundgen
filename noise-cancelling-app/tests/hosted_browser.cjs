// The browser half of tests/hosted_browser.py. Arguments: the hosted address, the Mac's own page, its plain server, a sound.

const assert = require("node:assert/strict");
const { chromium } = require("playwright");

const [hosted, local, plain, room] = process.argv.slice(2);
const sleep = (ms) => new Promise((resolve) => setTimeout(resolve, ms));
const get = async (path) => (await fetch(plain + path)).json();
const send = (command) => fetch(`${plain}/api/command`, { method: "POST", body: JSON.stringify(command) });

async function until(what, check, seconds = 20) {
  for (const end = Date.now() + seconds * 1000; Date.now() < end; await sleep(100)) {
    const value = await check();
    if (value) return value;
  }
  throw new Error(`never happened: ${what}`);
}

const meter = async () => (await get("/api/state")).phone_client_status.mic_meter;

async function open(context, address) {
  const page = await context.newPage();
  page.on("console", (message) => console.log(`  page: ${message.text()}`));
  await page.goto(address);
  await page.click("#start");
  return page;
}

// Blocks of sound, one every 20 ms, each naming the moment the page sent it. The Python side times their arrival.
async function sendBlocks(page, way, count) {
  await page.evaluate(async ([way, count]) => {
    const { sendSound } = await import("./link.js");
    for (let i = 0; i < count; i += 1) {
      const sent = performance.timeOrigin + performance.now();
      await sendSound(`/api/stream?clock=bench-${way}-${sent}&rate=8000&start=0`, new Float32Array(160));
      await new Promise((resolve) => setTimeout(resolve, 20));
    }
  }, [way, count]);
  await sleep(500);
}

(async () => {
  const browser = await chromium.launch({
    args: ["--use-fake-device-for-media-stream", "--use-fake-ui-for-media-stream", "--no-proxy-server",
      `--use-file-for-fake-audio-capture=${room}`],
  });
  const context = await browser.newContext({ permissions: ["microphone"] });
  // Only the Mac's own page has a certificate of its own making.
  const own = await browser.newContext({ permissions: ["microphone"], ignoreHTTPSErrors: true });
  const page = await open(context, hosted);

  await until("the heartbeat", async () => (await meter())?.is_streaming);
  console.log("ok: connected, and the heartbeat arrives");
  await until("sound", async () => {
    const response = await fetch(`${plain}/api/stream?clock=&after=0`);
    return (await response.arrayBuffer()).byteLength > 8000;
  });
  console.log("ok: sound arrives");
  await send({ kind: "enable_mic_meter", target_tone_frequencies_hz: [440],
    raw_capture: { capture_id: "one", label: "check", target_duration_sec: 2 } });
  await until("a tone reading", async () => (await get("/api/tone-bank")).telemetry?.tones?.length === 1);
  console.log("ok: a command reaches the page, and its readings come back");
  await until("the raw recording", async () => (await get("/api/command-log")).entries.some((e) => e.raw_audio_capture));
  console.log("ok: a two second raw recording arrives whole");

  await page.reload();
  const before = (await get("/api/state")).revision;
  await page.click("#start");
  await until("reconnecting", async () => (await page.textContent("#link")) === "connected", 30);
  await until("a new heartbeat", async () => (await get("/api/state")).revision > before);
  console.log("ok: a reload connects again");
  await page.close();

  for (const [way, address] of [["webrtc", hosted], ["https", local]]) {
    // No microphone here: the page's own sound would mix with the timed blocks.
    const timed = await (way === "https" ? own : context).newPage();
    await timed.goto(address);
    await timed.evaluate(async () => {
      const { follow } = await import("./link.js");
      await new Promise((ready) => follow(() => {}, (status) => status === "connected" && ready()));
    });
    await sendBlocks(timed, way, 500);
    await timed.close();
  }
  await browser.close();
})().catch((error) => {
  console.error(error);
  process.exit(1);
});
