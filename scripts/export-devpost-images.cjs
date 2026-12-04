// Reproduce the submission stills using only the recorded player's own views.
const assert = require("node:assert/strict");
const {createHash} = require("node:crypto");
const fs = require("node:fs/promises");
const path = require("node:path");
const {pathToFileURL} = require("node:url");
const {chromium} = require("playwright");
const browserOptions = require("./browser-options.cjs");

async function main() {
  const [input, output] = process.argv.slice(2);
  if (!input || !output) throw Error("Usage: export-devpost-images.cjs RECORDED_HTML OUTPUT_DIRECTORY");
  const source = pathToFileURL(path.resolve(input));
  const hash = bytes => createHash("sha256").update(bytes).digest("hex");
  const browser = await chromium.launch({...browserOptions,args:[...browserOptions.args,"--force-color-profile=srgb"]});
  try {
    const viewport = {width:1600,height:900};
    const page = await browser.newPage({viewport,deviceScaleFactor:1,reducedMotion:"reduce"});
    const consoleMessages=[], errors=[], images=[];
    page.on("console", m=>consoleMessages.push({type:m.type(),text:m.text()}));
    page.on("pageerror", e=>errors.push(e.message));
    await fs.mkdir(output,{recursive:true});
    const shots = [
      ["01-start-three-quarter.png",1,"Three-quarter"],
      ["02-controller-stopped-feet.png",41,"Feet close-up"],
      ["03-end-three-quarter.png",260,"Three-quarter"],
      ["04-comparison-charts.png",55,null]
    ];
    for (const [filename,seq,camera] of shots) {
      source.searchParams.set("view",camera ? "capture" : "charts");
      // Reload between stills so each uses the same native default and disabled playback.
      await page.goto(source.href);
      await page.waitForFunction(()=>document.querySelector("#cycle").max==="259");
      const info=await page.evaluate(async ({seq,camera})=>{
        const $=selector=>document.querySelector(selector);
        const data=JSON.parse($("#replay-data").textContent);
        const pair=data.presets.find(p=>p.id===$("#preset").value);
        if (pair.id!=="kill-left") throw Error("Expected the left-controller recording");
        const sample=data.runs[pair.comparison].cycles.find(c=>c.seq===seq);
        if (!sample) throw Error("Cycle missing from native recording");
        const lab=$("#recorded-lab"), selector=lab.querySelector(".lab-camera");
        if (camera) {
          if (lab.dataset.mode!=="3d" || selector.value!=="Three-quarter")
            throw Error("The default camera on the recorded 3D view is required");
          selector.value=camera;
          selector.dispatchEvent(new Event("change"));
        }
        const slider=$("#cycle");
        slider.value=seq-1;
        slider.dispatchEvent(new Event("input"));
        await new Promise(resolve=>requestAnimationFrame(()=>requestAnimationFrame(resolve)));
        if (Number(slider.value)!==seq-1 || !slider.getAttribute("aria-valuetext").startsWith("Cycle "+seq+","))
          throw Error("The player has not displayed the requested cycle");
        if (camera) {
          const caption=lab.querySelector(".lab-fault");
          const tags=Array.from(lab.querySelectorAll(".lab-foot-tag"),el=>({side:el.dataset.side,
            state:el.dataset.state,text:el.innerText}));
          if (tags.length!==2 || tags.some(t=>!t.text || t.state!==sample[t.side+"_status"]))
            throw Error("Foot labels differ from the selected native observation");
          if (seq===pair.fault_cycle && (caption.hidden || !/Supervisor takes over/.test(caption.textContent)))
            throw Error("The fault caption must be visible in the feet close-up");
          const box=lab.getBoundingClientRect();
          if (box.width!==1600 || box.height!==900 || box.x!==0 || box.y!==0) throw Error("Scene cropping changed");
          return {run:pair.comparison,cycle:seq,time_s:sample.time_s,camera:selector.value,tags,
            caption:caption.hidden ? null : caption.textContent,scope:lab.querySelector(".lab-scope").innerText,
            source:lab.querySelector(".lab-source").innerText};
        }
        const charts=Array.from(document.querySelectorAll("#charts .plot"));
        const marker=$("#event").innerText;
        if (charts.length!==4 || !marker.includes("cycle "+pair.fault_cycle)) throw Error("Fault marker is missing");
        for (const chart of charts) {
          const bounds=chart.getBoundingClientRect();
          if (bounds.top<0 || bounds.bottom>innerHeight || !chart.querySelector('line[stroke-dasharray="3 2"]'))
            throw Error("A chart or its fault marker would be cropped");
        }
        return {run:pair.comparison,cycle:seq,time_s:sample.time_s,marker,charts:charts.map(c=>c.querySelector("h3").textContent)};
      },{seq,camera});
      const bytes=await page.screenshot({path:path.join(output,filename),type:"png"});
      assert.equal(bytes.readUInt32BE(16),viewport.width);
      assert.equal(bytes.readUInt32BE(20),viewport.height);
      images.push({filename,...info,...viewport,bytes:bytes.length,sha256:hash(bytes)});
    }
    assert.deepEqual(consoleMessages,[]);
    assert.deepEqual(errors,[]);
    console.log(JSON.stringify({browser:browser.version(),source_sha256:hash(await fs.readFile(input)),images,consoleMessages,errors},null,2));
  } finally {await browser.close();}
}
main().catch(error=>{console.error(error);process.exitCode=1;});
