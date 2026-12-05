// Film the four archived host poses through the shared Side camera.
const assert = require("node:assert/strict");
const {spawnSync} = require("node:child_process");
const {createHash} = require("node:crypto");
const fs = require("node:fs/promises");
const http = require("node:http");
const path = require("node:path");
const {gunzipSync} = require("node:zlib");
const {chromium} = require("playwright");
const options = require("./browser-options.cjs");

const root = path.resolve(__dirname, "..");
const evidence = path.join(root, "evidence/above-knee/20261205-preview");
const landing = path.join(root, "studio/landing");
const arms = ["K1", "K2", "K3-1.0-0", "K3-1.5-0"];
const capture = "/studio/above-knee/capture.html";
const routes = new Map([[capture, "text/html"], ["/studio/static/lab.css", "text/css"],
  ["/studio/static/lab.js", "text/javascript"], ["/studio/static/vendor/three.module.js", "text/javascript"]]);
const sha = bytes => createHash("sha256").update(bytes).digest("hex");
function command(program, args, cwd) {
  const result = spawnSync(program, args, {cwd, encoding:"utf8", windowsHide:true});
  if (result.status !== 0) throw Error(result.error?.message || result.stderr);
  return result.stdout;
}

// Run in the browser. Compare actual mesh transforms and force arrows to the
// independent MuJoCo body/contact readback used for T32.
function checkGeometry(arm) {
  const refs = window.recording.arms[arm].references;
  let endpoint = 0, contact = 0, force = 0;
  for (const row of refs) {
    window.showPose(arm, row.step, "");
    const view = document.querySelector("#lab").readSceneGeometry();
    for (const [name, coords] of Object.entries(row.segments)) {
      for (const i of [0,1]) {
        const [x,z] = view.endpoints[name][i];
        endpoint = Math.max(endpoint, Math.hypot(x-coords[2*i], z-coords[2*i+1]));
      }
    }
    for (const side of ["left","right"]) {
      const measured = row.contacts[side], drawn = view.forces[side];
      force = Math.max(force, Math.hypot(...drawn.force.map((v,i)=>v-measured.force[i])));
      if (Boolean(drawn.point) !== Boolean(measured.point)) throw Error("Contact presence differs");
      if (drawn.point) contact = Math.max(contact, Math.hypot(...drawn.point.map((v,i)=>v-measured.point[i])));
    }
  }
  return {frames:refs.length, max_endpoint_error_m:endpoint, max_contact_error_m:contact, max_force_error_n:force};
}

async function main() {
  const packed = await fs.readFile(path.join(evidence,"poses.json.gz"));
  const verified = JSON.parse(await fs.readFile(path.join(evidence,"pose-fidelity.json")));
  assert.equal(sha(packed),verified.poses_sha256);
  const data = JSON.parse(gunzipSync(packed));
  const server = http.createServer(async (req,res)=>{
    if (!routes.has(req.url)) {res.writeHead(404).end(); return;}
    res.writeHead(200,{"content-type":routes.get(req.url)+"; charset=utf-8"});
    res.end(await fs.readFile(path.join(root, req.url)));
  });
  await new Promise(resolve=>server.listen(0,"127.0.0.1",resolve));
  let browser;
  try {
    browser = await chromium.launch({...options,args:[...options.args,"--force-color-profile=srgb"]});
    const page = await browser.newPage({viewport:{width:1120,height:630},deviceScaleFactor:1});
    const messages = [];
    page.on("console",msg=>messages.push([msg.type(),msg.text()]));
    page.on("pageerror",err=>messages.push(["error",err.message]));
    await page.goto("http://127.0.0.1:"+server.address().port+capture);
    await page.waitForFunction(()=>typeof window.showPose === "function");
    await page.evaluate(recording=>{window.recording=recording;}, data);
    const lab = page.locator("#lab");
    assert.equal(await lab.getAttribute("data-mode"),"3d");
    assert.equal(await lab.locator(".lab-camera").inputValue(),"Side");
    const geometry = {}, screenshots = {}, concat = ["ffconcat version 1.0"];
    await fs.mkdir(path.join(root,"runs"),{recursive:true});
    const folder = await fs.mkdtemp(path.join(root,"runs","knee-film-"));
    for (const arm of arms) {
      const result = geometry[arm] = await page.evaluate(checkGeometry,arm);
      assert.ok(result.frames===50 && result.max_endpoint_error_m<=.001 &&
        result.max_contact_error_m<=.001 && result.max_force_error_n<1e-9,JSON.stringify(result));
      for (let i=-1;i<=130;i++) {
        const step=Math.max(0,i)*8;
        const cue=i<0 ? "Starting pose · held" : i===130 ? "Final pose · held" : "Recorded motion · 1×";
        const shown=await page.evaluate(async ({arm,step,cue})=>{
          const state=window.showPose(arm,step,cue);
          await new Promise(done=>requestAnimationFrame(()=>requestAnimationFrame(done)));
          return {...state, label:document.querySelector(".lab-knee").innerText};
        },{arm,step,cue});
        if (i===-1) {
          for (const label of [".lab-foot-tag[data-side=left]",".lab-foot-tag[data-side=right]",".lab-support",".lab-knee"])
            assert.ok(await lab.locator(label).isVisible(),label);
        }
        assert.equal(shown.lost,arm!=="K1" && step>=328);
        const name=arm+"-"+String(i+1).padStart(3,"0")+".png";
        const bytes=await page.screenshot({path:path.join(folder,name),type:"png"});
        assert.deepEqual(messages,[]);
        concat.push("file '"+name+"'","option framerate 50","duration "+(i<0?"4.00":i===130?"5.40":"0.02"));
        let shot;
        if (arm==="K2" && step===328) {assert.equal(shown.cycle,83); shot="k2-cycle-83";}
        if (arm==="K2" && step===1040) shot="k2-final";
        if (arm==="K3-1.0-0" && shown.brakeState==="slipping" && !screenshots["k3-slip"] && step>=520) shot="k3-slip";
        if (shot) {
          await fs.writeFile(path.join(evidence,shot+".png"),bytes);
          screenshots[shot]={arm,step,cycle:shown.cycle,knee:shown.label};
        }
        if (arm==="K1" && i===-1) await fs.writeFile(path.join(landing,"above-knee-poster.png"),bytes);
      }
      console.log(arm+" rendered");
    }
    assert.equal(Object.keys(screenshots).length,3);
    assert.deepEqual(messages,[]);
    concat.push("file 'K3-1.5-0-131.png'","option framerate 50");
    await fs.writeFile(path.join(folder,"frames.ffconcat"),concat.join("\n")+"\n");
    const clip=path.join(landing,"above-knee.webm");
    command("ffmpeg",["-y","-nostdin","-v","error","-f","concat","-safe","0","-i","frames.ffconcat",
      "-t","48","-vf","fps=50","-an","-c:v","libvpx-vp9","-pix_fmt","yuv420p","-crf","28","-b:v","0",
      "-deadline","good","-cpu-used","5","-row-mt","1","-threads","4",clip],folder);
    const probe=JSON.parse(command("ffprobe",["-v","error","-count_frames","-show_entries",
      "stream=codec_name,width,height,r_frame_rate,nb_read_frames:format=duration,size","-of","json",clip],folder));
    assert.equal(probe.streams[0].nb_read_frames,"2400");
    assert.equal(Number(probe.format.duration),48);
    const report={browser:browser.version(),camera:"Side",arms,geometry,screenshots,console:messages,
      poses_sha256:sha(packed),clip_sha256:sha(await fs.readFile(clip)),probe,
      seconds_per_arm:{starting_pose_hold:4,motion_at_1x:2.6,final_pose_hold:5.4},fault_step:328};
    await fs.writeFile(path.join(evidence,"render-fidelity.json"),JSON.stringify(report,null,2)+"\n");
  } finally {
    if (browser) await browser.close();
    server.close();
  }
}
main().catch(err=>{console.error(err);process.exitCode=1;});
