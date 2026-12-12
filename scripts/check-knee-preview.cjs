// Audit the built landing section, media decoding, placement and full transfer size.
const assert = require("node:assert/strict");
const fs = require("node:fs/promises");
const path = require("node:path");
const {chromium} = require("playwright");
const options = require("./browser-options.cjs");
const root = path.resolve(__dirname, "..");

async function main() {
  const [url, output] = process.argv.slice(2);
  if (!url || !output) throw Error("Usage: check-knee-preview.cjs PUBLIC_URL EVIDENCE_DIR");
  await fs.mkdir(output,{recursive:true});
  const browser = await chromium.launch({...options,args:[...options.args,"--enable-unsafe-swiftshader"]});
  try {
    const page = await browser.newPage({viewport:{width:1280,height:800}});
    const consoleMessages=[], failures=[], urls=new Set();
    page.on("console",msg=>consoleMessages.push([msg.type(),msg.text()]));
    page.on("pageerror",err=>failures.push(err.message));
    page.on("response",response=>{
      if (!response.url().startsWith(url)) return;
      urls.add(response.url());
      if (response.status()>=400) failures.push(response.url()+" "+response.status());
    });
    await page.goto(url);
    await page.frameLocator("#recording").locator("#recorded-lab canvas").waitFor();
    const section=page.locator("#above-knee-preview");
    assert.equal(await section.evaluate(el=>el===document.querySelector("main").lastElementChild &&
      Boolean(document.querySelector("#qnx").compareDocumentPosition(el) & Node.DOCUMENT_POSITION_FOLLOWING)),true);
    const sentences=await section.locator("#knee-description p").allTextContents();
    assert.deepEqual(sentences,[
      "In a host simulation, losing the controller of a virtual prosthetic knee under load let the knee fold about 40 degrees.",
      "A fixed brake sized for standing load slowed the fold, then slipped. A stronger brake held, but the body leaned harder on its support, and in the reverse transfer it stopped the knee from bending when it needed to.",
      "A fixed brake cannot both hold and release, so the above-knee preview was not built. That trade-off is the next research question."
    ]);
    assert.match(await section.getByRole("link",{name:"Read the full feasibility report"}).getAttribute("href"),
      /\/evidence\/above-knee\/20261205-feasibility\/report\.md$/);
    await section.scrollIntoViewIfNeeded();
    await section.screenshot({path:path.join(output,"landing-section.png")});
    const playback=await section.locator("video").evaluate(async video=>{
      video.muted=true;
      // Verify the decoded timeline even on static HTTP hosts without Range support.
      video.playbackRate=2;
      const targets=[4.82,16.82,28.82,40.82,47.8], samples=[];
      const presented=new Promise((resolve,reject)=>{
        const timer=setTimeout(()=>reject(Error("Timed out waiting for all four arms")),60000);
        function inspect(now,frame) {
          if (frame.mediaTime>=targets[samples.length]) samples.push(frame.mediaTime);
          if (samples.length<targets.length) video.requestVideoFrameCallback(inspect);
          else {clearTimeout(timer);resolve();}
        }
        video.requestVideoFrameCallback(inspect);
      });
      await video.play();
      await presented;
      video.pause();
      if (video.error || samples.some((t,i)=>t<targets[i] || t-targets[i]>.3)) throw Error("Missing decoded frame");
      return {seconds:video.duration,width:video.videoWidth,height:video.videoHeight,decoded_frame_seconds:samples};
    });
    assert.equal(playback.seconds,48);
    assert.deepEqual([playback.width,playback.height],[1120,630]);
    await page.setViewportSize({width:390,height:844});
    assert.ok(await section.evaluate(el=>el.scrollWidth<=innerWidth && document.documentElement.scrollWidth<=innerWidth));
    const assets={};
    for (const raw of urls) {
      const asset=new URL(raw);asset.search="";asset.hash="";
      if (asset.href in assets) continue;
      const response=await page.request.get(asset.href);
      assert.equal(response.status(),200);
      assets[asset.href]=(await response.body()).length;
    }
    const sizes=Object.fromEntries(Object.entries(assets).map(([key,value])=>[new URL(key).pathname,value]));
    for(const file of ["/","/landing.css","/landing.js","/compare.html","/above-knee-poster.png","/above-knee.webm"])
      assert.ok(sizes[file]>0,file);
    const total=Object.values(sizes).reduce((sum,size)=>sum+size,0);
    assert.ok(total<8_000_000,"Landing and media exceed 8 MB: "+total);
    assert.deepEqual(consoleMessages,[]);
    assert.deepEqual(failures,[]);
    const result={status:"PASS",browser:browser.version(),playback,console:consoleMessages,
      errors:failures,assets_bytes:sizes,total_bytes:total,budget_bytes:8_000_000,mobile_width:390};
    await fs.writeFile(path.join(output,"landing-check.json"),JSON.stringify(result,null,2)+"\n");
    console.log(JSON.stringify(result));
  } finally {await browser.close();}
}
main().catch(err=>{console.error(err);process.exitCode=1;});
