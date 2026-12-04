// Verify the delivered browser fallback on the landing page, comparison and disconnected file.
const assert = require("node:assert/strict");
const {createHash} = require("node:crypto");
const fs = require("node:fs/promises");
const path = require("node:path");
const {pathToFileURL} = require("node:url");
const {chromium} = require("playwright");
const browserOptions = require("./browser-options.cjs");

const [publicUrl, offlinePage, receipt] = process.argv.slice(2);
const manifest = require("../studio/replay/media/manifest.json");
const label = "Pre-rendered from the recorded QNX run";
const title = "Left ankle controller stopped";

async function check(context, location, landing, offline) {
  const page = await context.newPage();
  const errors = [], consoleMessages = [], network = [];
  page.on("pageerror", error => errors.push(error.message));
  page.on("console", message => {
    consoleMessages.push({type:message.type(),text:message.text()});
  });
  page.on("request", request => {
    if (/^https?:/.test(request.url())) network.push(request.url());
  });
  try {
    await page.goto(location);
    const frame = landing ? await (await page.locator("#recording").elementHandle()).contentFrame() : page.mainFrame();
    const figure = frame.locator("#recorded-clip");
    await figure.waitFor();
    assert.equal(await figure.locator("figcaption span").innerText(), label);
    assert.equal(await figure.locator("#clip-run").innerText(), title);
    assert.equal(await frame.locator("#recorded-lab").getAttribute("data-mode"), "planar");
    const video = figure.locator("video");
    const poster = await video.getAttribute("poster");
    const src = await video.getAttribute("src");
    for (const [url, mime, file] of [[poster,"image/png","cycle-41.png"], [src,"video/webm","left-controller.webm"]]) {
      const prefix = "data:" + mime + ";base64,";
      assert.ok(url.startsWith(prefix));
      const hash = createHash("sha256").update(Buffer.from(url.slice(prefix.length), "base64")).digest("hex");
      assert.equal(hash, manifest.sha256[file]);
    }
    const planar = frame.locator("#replay-planar");
    assert.ok(await planar.isVisible());
    assert.ok(await planar.locator("svg").count() > 0);
    const clipBounds = await figure.boundingBox(), planarBounds = await planar.boundingBox();
    assert.ok(planarBounds.y >= clipBounds.y + clipBounds.height - 1);
    assert.ok(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth + 1));
    await video.scrollIntoViewIfNeeded();
    const playback = await video.evaluate(async element => {
      element.muted = true;
      await element.play();
      await new Promise((resolve, reject) => {
        const timeout = setTimeout(() => reject(Error("VP9 playback produced no video frame")), 10000);
        element.requestVideoFrameCallback(() => {clearTimeout(timeout); resolve();});
      });
      element.pause();
      return {width:element.videoWidth, height:element.videoHeight, seconds:element.duration};
    });
    assert.equal(playback.width, 1280);
    assert.equal(playback.height, 720);
    assert.ok(Math.abs(playback.seconds - manifest.observed_cycles.length / manifest.fps) < 0.001);
    const slider = frame.locator("#cycle");
    await slider.focus();
    await slider.press("End");
    assert.match(await slider.getAttribute("aria-valuetext"), /Cycle 260,/);
    if (!landing) {
      await frame.locator("#preset").selectOption("kill-right");
      assert.equal(await frame.locator("#preset").inputValue(), "kill-right");
      assert.equal(await figure.locator("#clip-run").innerText(), title);
    }
    assert.deepEqual(errors, []);
    assert.deepEqual(consoleMessages, []);
    if (offline) assert.deepEqual(network, []);
    return {view:offline ? "disconnected file" : landing ? "landing iframe" : "comparison",
      label, source_title:title, poster_cycle:41, planar_scrub:true,
      video_played:true, ...playback, page_errors:errors, console_messages:consoleMessages,
      offline_http_requests:offline ? network : undefined};
  } finally {
    await page.close();
  }
}

async function main() {
  if (!publicUrl || !offlinePage) throw Error("Usage: check-fallback-media.cjs PUBLIC_URL OFFLINE_HTML [RECEIPT_JSON]");
  const browser = await chromium.launch({...browserOptions, args:[...browserOptions.args, "--disable-webgl"]});
  try {
    const context = await browser.newContext({viewport:{width:390,height:844}});
    const results = [await check(context, publicUrl, true, false),
      await check(context, new URL("compare.html", publicUrl).href, false, false)];
    await context.setOffline(true);
    results.push(await check(context, pathToFileURL(path.resolve(offlinePage)).href, false, true));
    const report = JSON.stringify({result:"PASS", browser:browser.version(), width:390, results}, null, 2) + "\n";
    if (receipt) {
      await fs.mkdir(path.dirname(receipt), {recursive:true});
      await fs.writeFile(receipt, report);
    }
    process.stdout.write(report);
  } finally {
    await browser.close();
  }
}
main().catch(error => { console.error(error); process.exitCode = 1; });
