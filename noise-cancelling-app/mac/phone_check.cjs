// The phone for `Quiet --link-check`: Chromium with a made-up microphone opens the address given. Needs playwright.
const fs = require("node:fs");
const path = require("node:path");
const { chromium } = require("playwright");

// A tone with a little noise, never exactly zero, which the page would read as lost sound.
function room(file) {
  const rate = 48000, count = 10 * rate, data = Buffer.alloc(44 + 2 * count);
  data.write("RIFF", 0);
  data.writeUInt32LE(36 + 2 * count, 4);
  data.write("WAVEfmt ", 8);
  [16, 0x10001, rate, 2 * rate, 0x100002].forEach((value, i) => data.writeUInt32LE(value, 16 + 4 * i));
  data.write("data", 36);
  data.writeUInt32LE(2 * count, 40);
  for (let n = 0; n < count; n += 1) {
    const value = 3000 * Math.sin((2 * Math.PI * 440 * n) / rate) + (Math.random() < 0.5 ? -20 : 20);
    data.writeInt16LE(Math.round(value), 44 + 2 * n);
  }
  fs.writeFileSync(file, data);
  return file;
}

(async () => {
  const sound = room(path.join(__dirname, "build", "room.wav"));
  const browser = await chromium.launch({
    args: ["--use-fake-device-for-media-stream", "--use-fake-ui-for-media-stream", "--no-proxy-server",
      `--use-file-for-fake-audio-capture=${sound}`],
  });
  const context = await browser.newContext({ permissions: ["microphone"] });
  const page = await context.newPage();
  page.on("console", (message) => console.log(`  page: ${message.text()}`));
  await page.goto(process.argv[2]);
  await page.click("#start");
  await new Promise((resolve) => setTimeout(resolve, Number(process.argv[3] ?? 40) * 1000));
  console.log(`  page says: ${await page.textContent("#link")}; ${await page.textContent("#problem")}`);
  await browser.close();
})().catch((error) => {
  console.error(error);
  process.exit(1);
});
