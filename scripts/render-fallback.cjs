// Capture the ordinary recorded player's 1x playback on a deterministic animation clock.
const assert = require("node:assert/strict");
const {spawnSync} = require("node:child_process");
const {createHash} = require("node:crypto");
const fs = require("node:fs/promises");
const os = require("node:os");
const path = require("node:path");
const {pathToFileURL} = require("node:url");
const {chromium} = require("playwright");
const browserOptions = require("./browser-options.cjs");

const width = 1280, height = 720, fps = 25;
const hash = bytes => createHash("sha256").update(bytes).digest("hex");
function run(program, args) {
  const result = spawnSync(program, args, {encoding:"utf8", windowsHide:true, maxBuffer:8*1024*1024});
  if (result.status!==0) throw Error(result.error?.message || result.stderr || program+" failed");
  return result.stdout;
}

async function capture(source, folder) {
  const browser = await chromium.launch({...browserOptions, args:[
    "--use-gl=angle","--use-angle=swiftshader","--enable-unsafe-swiftshader","--force-color-profile=srgb"
  ]});
  try {
    const page = await browser.newPage({viewport:{width,height}, deviceScaleFactor:1, reducedMotion:"no-preference"});
    const errors = [];
    page.on("pageerror", e=>errors.push(e.message));
    // Screenshots and encoding can take longer than a video frame. Step the
    // unmodified playback, pulse and drawing callbacks by *video* time.
    await page.addInitScript(() => {
      let now=1000, next=0;
      const callbacks=new Map();
      Object.defineProperty(performance,"now",{value:()=>now});
      window.requestAnimationFrame=fn=>{callbacks.set(++next,fn);return next;};
      window.cancelAnimationFrame=id=>callbacks.delete(id);
      window.advanceCapture=ms=>{
        now=1000+ms;
        // Playback selects the observation, then the WebGL view paints it.
        for (let pass=0;pass<2;pass++) {
          const batch=[...callbacks.values()];
          callbacks.clear();
          for (const cb of batch) cb(now);
        }
      };
    });
    const url = pathToFileURL(path.resolve(source));
    url.searchParams.set("view","capture");
    await page.goto(url.href);
    const runInfo = await page.evaluate(() => {
      const lab=document.querySelector("#recorded-lab"), preset=document.querySelector("#preset");
      if (lab.dataset.mode!=="3d" || preset.value!=="kill-left") throw Error("The recorded 3D left-loss preset is required");
      const checked = [...lab.querySelectorAll("label")].find(l=>l.textContent.includes("Engineering overlay"));
      if (!checked?.querySelector("input").checked || document.querySelector("#speed").value!=="1")
        throw Error("Engineering overlay and 1x playback are required");
      const data=JSON.parse(document.querySelector("#replay-data").textContent);
      const choice=data.presets.find(p=>p.id===preset.value), run=data.runs[choice.comparison], cycles=run.cycles;
      const input=document.querySelector("#cycle");
      input.value=0;input.dispatchEvent(new Event("input"));
      window.advanceCapture(0);
      const dimensions=lab.getBoundingClientRect();
      if (dimensions.x!==0 || dimensions.y!==0 || dimensions.width!==1280 || dimensions.height!==720)
        throw Error("Capture viewport did not fill 1280 × 720");
      document.querySelector("#play").click();
      return {session:choice.comparison, preset:choice.id, fault_cycle:choice.fault_cycle,
        camera:lab.querySelector(".lab-camera").value, observations:cycles.map(c=>({seq:c.seq,time_s:c.time_s}))};
    });
    const times=runInfo.observations, start=times[0].time_s;
    const endMs=(times.at(-1).time_s-start)*1000;
    const lastFrame=Math.ceil(endMs*fps/1000);
    const seen=[];
    for (let i=0;i<=lastFrame;i++) {
      const elapsed=i*1000/fps;
      const shown=await page.evaluate(ms=>{
        window.advanceCapture(ms);
        return Number(document.querySelector("#cycle").value);
      }, elapsed);
      const expected=times.findLastIndex(s=>s.time_s<=start+elapsed*.001);
      assert.equal(shown,expected,"Video clock and recorded observation differ at frame "+i);
      seen.push(times[shown].seq);
      const bytes=await page.screenshot({type:"png"});
      await fs.writeFile(path.join(folder,"frame-"+String(i).padStart(4,"0")+".png"),bytes);
      if (times[shown].seq===runInfo.fault_cycle) await fs.writeFile(path.join(folder,"cycle-41.png"),bytes);
    }
    assert.equal(seen[0],times[0].seq);
    assert.equal(seen.at(-1),times.at(-1).seq);
    assert.ok(seen.includes(runInfo.fault_cycle),"The poster requires the actual fault observation");
    assert.deepEqual(errors,[]);
    const {observations,...info}=runInfo;
    return {...info, browser:browser.version(), width,height,fps, observed_cycles:seen};
  } finally { await browser.close(); }
}

async function main() {
  const [source,destination]=process.argv.slice(2);
  if (!source || !destination) throw Error("Usage: render-fallback.cjs CAPTURE_HTML OUTPUT_DIRECTORY");
  const folder=await fs.mkdtemp(path.join(os.tmpdir(),"regain-fallback-"));
  try {
    const info=await capture(source,folder);
    const clip=path.join(folder,"left-controller.webm");
    run("ffmpeg",["-nostdin","-v","error","-framerate",String(fps),"-i",path.join(folder,"frame-%04d.png"),
      "-an","-c:v","libvpx-vp9","-crf","25","-b:v","0","-pix_fmt","yuv420p","-threads","1","-row-mt","0",
      "-deadline","good","-cpu-used","4","-map_metadata","-1","-fflags","+bitexact","-flags:v","+bitexact",clip]);
    const probe=JSON.parse(run("ffprobe",["-v","error","-select_streams","v:0","-show_entries",
      "stream=codec_name,width,height","-of","json",clip])).streams[0];
    assert.deepEqual(probe,{codec_name:"vp9",width,height});
    const decoded=run("ffmpeg",["-nostdin","-v","error","-i",clip,"-map","0:v:0","-pix_fmt","yuv420p",
      "-hash","sha256","-f","framehash","-"]).split(/\r?\n/).filter(l=>l && !l.startsWith("#"))
      .map(l=>l.split(",").at(-1).trim());
    assert.equal(decoded.length,info.observed_cycles.length);
    assert.ok(decoded.every(h=>/^[a-f0-9]{64}$/.test(h)));
    const sha256={};
    await fs.mkdir(destination,{recursive:true});
    for (const name of ["left-controller.webm","cycle-41.png"]) {
      const bytes=await fs.readFile(path.join(folder,name));
      if (name.endsWith(".webm")) assert.ok(bytes.length<3_000_000,"Reduce capture FPS before reducing resolution");
      sha256[name]=hash(bytes);
      await fs.writeFile(path.join(destination,name),bytes);
    }
    const manifest={...info,codec:probe.codec_name,encoder:run("ffmpeg",["-version"]).split(/\r?\n/)[0],
      capture_source_sha256:hash(await fs.readFile(source)),sha256,decoded_frame_sha256:decoded};
    await fs.writeFile(path.join(destination,"manifest.json"),JSON.stringify(manifest,null,2)+"\n");
    console.log(info.observed_cycles.length+" frames · "+width+"×"+height+" · "+fps+" fps · "+probe.codec_name);
    console.log("Video SHA-256 "+sha256["left-controller.webm"]);
  } finally {
    for (const name of await fs.readdir(folder)) await fs.unlink(path.join(folder,name));
    await fs.rmdir(folder);
  }
}
main().catch(e=>{console.error(e);process.exitCode=1;});
