// Capture committed replays only. A frame index here always means recorded simulation time.
const fs = require("node:fs/promises");
const {spawn} = require("node:child_process");
const {once} = require("node:events");
const {gunzipSync} = require("node:zlib");
const {createHash} = require("node:crypto");
const assert = require("node:assert/strict");
const path = require("node:path");
const {pathToFileURL} = require("node:url");
const http = require("node:http");
const {chromium} = require("playwright");
const options = require("../scripts/browser-options.cjs");
const root = path.resolve(__dirname,"..");
const output = path.join(__dirname,"out","shots");
const hash = bytes => createHash("sha256").update(bytes).digest("hex");
const source = path.join(root,"site/index.html");
const poseFile=path.join(root,"evidence/above-knee/20261205-preview/poses.json.gz");
const fps=30;

async function film(page, name, draw, steps, summary, stills={}) {
  const file=path.join(output,name+".mp4");
  const encoder=spawn("ffmpeg",["-nostdin","-y","-hide_banner","-v","error","-f","image2pipe",
    "-framerate","30","-c:v","png","-i","pipe:0","-an","-c:v","libx264","-threads","4",
    "-preset","veryfast","-crf","15","-profile:v","high","-pix_fmt","yuv420p",file],
    {stdio:["pipe","ignore","inherit"],windowsHide:true});
  const exited=once(encoder,"close");
  const observations=[];
  try {
    for(const step of steps) {
      observations.push(await draw(step));
      const frame=await page.screenshot({type:"png"});
      assert.equal(frame.readUInt32BE(16),1920);
      assert.equal(frame.readUInt32BE(20),1080);
      if(stills[step]) await fs.writeFile(path.join(output,stills[step]+".png"),frame);
      if(!encoder.stdin.write(frame)) await once(encoder.stdin,"drain");
    }
    encoder.stdin.end();
    const [code]=await exited;
    assert.equal(code,0);
  } finally {if(encoder.exitCode===null) encoder.kill();}
  return {name,frames:steps.length,fps,observations,sha256:hash(await fs.readFile(file)),...summary};
}

async function main() {
  await fs.mkdir(output,{recursive:true});
  const routes={"/studio/above-knee/capture.html":"text/html","/studio/static/lab.js":"text/javascript",
    "/studio/static/lab.css":"text/css","/studio/static/vendor/three.module.js":"text/javascript"};
  const server=http.createServer(async(req,res)=>{
    if(!Object.hasOwn(routes,req.url)) return res.writeHead(404).end();
    res.writeHead(200,{"content-type":routes[req.url]+"; charset=utf-8"});
    res.end(await fs.readFile(path.join(root,req.url)));
  });
  await new Promise(done=>server.listen(0,"127.0.0.1",done));
  const browser=await chromium.launch({...options,args:[...options.args,"--force-color-profile=srgb"]});
  const receipts=[], messages=[];
  try {
    const page=await browser.newPage({viewport:{width:1920,height:1080}});
    page.on("pageerror",err=>messages.push(err.message));
    page.on("console",msg=>messages.push(msg.text()));
    // Drive the player's ordinary animation callbacks on a video clock.
    await page.addInitScript(()=>{
      let now=1000,id=0;const batch=new Map();
      Object.defineProperty(performance,"now",{value:()=>now});
      window.requestAnimationFrame=fn=>{batch.set(++id,fn);return id;};
      window.cancelAnimationFrame=key=>batch.delete(key);
      window.paintAt=ms=>{now=1000+ms;for(let i=0;i<3;i++){
        const work=[...batch.values()];batch.clear();for(const fn of work) fn(now);}};
    });
    const fileURL=pathToFileURL(source); fileURL.searchParams.set("view","capture");
    const nativeHash=hash(await fs.readFile(source));
    for(const [name,preset,camera,overlay] of [["rehab","kill-left","Three-quarter",false],
        ["left-feet","kill-left","Feet close-up",true],["left-end","kill-left","Three-quarter",true],
        ["trade-side","tradeoff","Side",true]]) {
      await page.goto(fileURL.href);
      const id=await page.evaluate(({preset,camera,overlay})=>{
        const lab=document.querySelector("#recorded-lab"),select=document.querySelector("#preset");
        assertMode();
        function assertMode(){if(lab.dataset.mode!=="3d") throw Error("WebGL required");}
        select.value=preset;select.dispatchEvent(new Event("change"));
        const cam=lab.querySelector(".lab-camera");cam.value=camera;cam.dispatchEvent(new Event("change"));
        for(const [text,value] of [["Cinematic",!overlay],["Engineering overlay",overlay]]){
          const check=[...lab.querySelectorAll("label")].find(l=>l.textContent.includes(text)).querySelector("input");
          if(check.checked!==value) check.click();
        }
        const payload=JSON.parse(document.querySelector("#replay-data").textContent);
        return payload.presets.find(p=>p.id===preset).comparison;
      },{preset,camera,overlay});
      const steps=Array.from({length:79},(_,i)=>Math.min(260,1+Math.floor(i*100/fps)));
      const stills=name==="left-feet"?{41:"fault-41"}:name==="left-end"?{260:"end-260"}:name==="rehab"?{1:"rehab-start",260:"rehab-end"}:{260:"trade-end"};
      receipts.push(await film(page,name,seq=>page.evaluate(s=>{
        const slider=document.querySelector("#cycle");slider.value=s-1;slider.dispatchEvent(new Event("input"));
        window.paintAt((s-1)*10);
        if(!slider.getAttribute("aria-valuetext").startsWith("Cycle "+s+",")) throw Error("Unexpected cycle");
        return s;
      },seq),steps,{source:"site/index.html",source_sha256:nativeHash,session:id,camera,overlay},stills));
      console.log(name);
    }
    await page.close();
    const scale=1920/1120;
    const host=await browser.newPage({viewport:{width:1120,height:630},deviceScaleFactor:scale});
    host.on("console",msg=>messages.push(msg.text()));host.on("pageerror",err=>messages.push(err.message));
    await host.goto("http://127.0.0.1:"+server.address().port+"/studio/above-knee/capture.html");
    await host.waitForFunction(()=>typeof window.showPose==="function");
    const bytes=await fs.readFile(poseFile);
    const receipt=JSON.parse(await fs.readFile(path.join(path.dirname(poseFile),"pose-fidelity.json")));
    assert.equal(hash(bytes),receipt.poses_sha256);
    await host.evaluate(poses=>{window.recording=poses;},JSON.parse(gunzipSync(bytes)));
    for(const [name,arm] of [["k2","K2"],["k3-fixed","K3-1.0-0"],["k3-strong","K3-1.5-0"]]){
      const steps=Array.from({length:79},(_,i)=>Math.min(1040,Math.floor(i*400/fps)));
      receipts.push(await film(host,name,step=>host.evaluate(async ({arm,step})=>{
        const shown=window.showPose(arm,step,"Recorded motion · 1×");
        await new Promise(done=>requestAnimationFrame(()=>requestAnimationFrame(done)));return shown.step;
      },{arm,step}),steps,{source:"evidence/above-knee/20261205-preview/poses.json.gz",source_sha256:hash(bytes),arm,camera:"Side"},
      {1040:name+"-end"}));console.log(name);
    }
    assert.deepEqual(messages,[]);
    const files=await fs.readdir(output);
    const stillHashes={};
    for(const name of files.filter(f=>f.endsWith(".png"))) stillHashes[name]=hash(await fs.readFile(path.join(output,name)));
    await fs.writeFile(path.join(__dirname,"recorded-shots.json"),JSON.stringify({browser:browser.version(),width:1920,
      height:1080,fps,console:messages,clips:receipts,stills_sha256:stillHashes},null,2)+"\n");
  } finally {await browser.close();server.close();}
}
main().catch(e=>{console.error(e);process.exitCode=1;});
