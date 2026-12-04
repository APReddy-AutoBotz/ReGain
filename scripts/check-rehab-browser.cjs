// Real rendered transforms, native replay fidelity, mobile, software WebGL and 2D fallback.
const assert = require("node:assert/strict");
const fs = require("node:fs/promises");
const path = require("node:path");
const {gunzipSync} = require("node:zlib");
const {chromium} = require("playwright");
const browserOptions = require("./browser-options.cjs");
const root = path.resolve(__dirname, "..");
async function checkRecordedStop(page,base) {
  // The four advertised comparisons include degradation, but none ends in STOP.
  // The default-off trial shares their initial state and X2 history up to cycle 41.
  const name="evidence/v2/20261201-stage-d/faults/two-f-default-off-1.jsonl.gz";
  const bytes=await fs.readFile(path.join(root,name));
  const last=JSON.parse(gunzipSync(bytes).toString("utf8").trimEnd().split("\n").at(-1));
  assert.equal(last.applied,null);
  const frame=await page.evaluate(seq=>{
    const records=JSON.parse(document.querySelector("#replay-data").textContent);
    const pair=records.presets.find(p=>p.id==="kill-left"), samples=records.runs[pair.baseline].cycles;
    const sample=samples.find(c=>c.seq===seq);
    return {seq,pose:sample.pose,contacts:sample.contacts,support:sample.support_x_n,
      initialPose:samples[0].pose,model:records.model,two:true,first:1,last:seq};
  },last.seq);
  frame.states={};
  for(const side of ["left","right"]) {
    assert.deepEqual(frame.contacts[side].force,last.observation[side].ground_force_vector_n);
    frame.states[side]=last.decision.joints[side+"_ankle"].status;
    assert.equal(frame.states[side],"STOP");
  }
  const fixture=new URL("state-cue-check.html",base).href;
  await page.route(fixture,route=>route.fulfill({contentType:"text/html",
    body:'<link rel="stylesheet" href="lab.css"><main></main><div id="planar"></div>'}));
  await page.goto(fixture);
  const drawn=await page.evaluate(async f=>{
    const {ReGainLab}=await import("./lab.js");
    const host=document.querySelector("main");
    ReGainLab.mount(host,document.querySelector("#planar")).update(f);
    await new Promise(resolve=>requestAnimationFrame(()=>requestAnimationFrame(resolve)));
    return Object.fromEntries(Object.entries(host.readSceneVisibility().sides).map(([s,v])=>
      [s,{ring:v.ring_color,bar:v.tag_bar,word:v.tag.text.split("\n").at(-1)}]));
  },{...frame,session:last.session_id,source:"Recorded QNX STOP"});
  for(const side of ["left","right"]) assert.deepEqual(drawn[side],
    {ring:"#c42d36",bar:"rgb(196, 45, 54)",word:"Stopped"});
  return {source:name,cycle:last.seq,drawn};
}
async function run() {
  const [url, directory] = process.argv.slice(2);
  if (!url || !directory) throw Error("Usage: node check-rehab-browser.cjs PUBLIC_URL OUTPUT_DIR");
  await fs.mkdir(directory,{recursive:true});
  const qa = JSON.parse(gunzipSync(await fs.readFile(path.join(root,"evidence/final/20261204-poses/t32-reference.json.gz"))));
  const options = browserOptions;
  const browser = await chromium.launch(options);
  const result = {browser:browser.version(),viewport:[1280,720],presets:{},screenshots:[]};
  async function shot(page,name) {
    await page.screenshot({path:path.join(directory,name+".png")}); result.screenshots.push(name+".png");
  }
  try {
    const page = await browser.newPage({viewport:{width:1280,height:720},deviceScaleFactor:1});
    const errors=[];
    page.on("pageerror",e=>errors.push(e.message));
    const base=new URL(url);
    await page.goto(base.href);
    const embedded = page.frameLocator("#recording");
    await embedded.locator('#recorded-lab[data-mode="3d"] canvas').waitFor();
    await embedded.locator('.lab-foot-tag[data-side="left"]').getByText(/N/).waitFor();
    await shot(page,"landing");
    await page.setViewportSize({width:390,height:844});
    assert.equal(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth),true);
    await shot(page,"mobile-390");
    await page.setViewportSize({width:1280,height:720});
    await page.goto(new URL("compare.html",base).href);
    await page.locator('#recorded-lab[data-mode="3d"] canvas').waitFor();
    const combos=await page.locator("#preset option").evaluateAll(nodes=>nodes.map(n=>n.value));
    for(const preset of combos) {
      await page.selectOption("#preset",preset);
      const session=await page.evaluate((selected)=>{
        const data=JSON.parse(document.querySelector("#replay-data").textContent);
        return data.presets.find(p=>p.id===selected).comparison;
      },preset);
      const ref=qa.runs[session];
      assert.equal(ref.length,50);
      const fidelity=await page.evaluate(({ref,session})=>{
        const data=JSON.parse(document.querySelector("#replay-data").textContent);
        const samples=data.runs[session].cycles;
        let endpoint=0, newtons=0, contact=0;
        for(const row of ref) {
          const input=document.querySelector("#cycle");
          input.value=samples.findIndex(s=>s.seq===row.seq);
          input.dispatchEvent(new Event("input"));
          const rendered=document.querySelector("#recorded-lab").readSceneGeometry();
          for(const [name, coords] of Object.entries(row.segments)) {
            const pair=rendered.endpoints[name];
            for(const i of [0,1]) endpoint=Math.max(endpoint,Math.hypot(pair[i][0]-coords[2*i],pair[i][1]-coords[2*i+1]));
          }
          for(const side of ["left","right"]) {
            const measured=row.contacts[side], drawn=rendered.forces[side];
            newtons=Math.max(newtons,Math.hypot(...drawn.force.map((v,i)=>v-measured.force[i])));
            if (measured.point && drawn.point) contact=Math.max(contact,Math.hypot(...drawn.point.map((v,i)=>v-measured.point[i])));
            else if (Boolean(measured.point)!==Boolean(drawn.point)) throw Error("Contact origin missing");
          }
        }
        return {frames:ref.length,max_endpoint_error_m:endpoint,max_force_error_n:newtons,max_contact_error_m:contact};
      },{ref,session});
      result.presets[preset]=fidelity;
      assert.ok(fidelity.max_endpoint_error_m<=.001,JSON.stringify(fidelity));
      assert.ok(fidelity.max_contact_error_m<=.001,JSON.stringify(fidelity));
      assert.ok(fidelity.max_force_error_n<1e-9,JSON.stringify(fidelity));
    }
    const lab=page.locator("#recorded-lab");
    const visibility={cases:[],failures:[]};
    const colors={APPROVED:["#e1e4e6","rgb(225, 228, 230)","Approved"],
      DEGRADED_APPROVED:["#db920d","rgb(219, 146, 13)","Degraded"],STOP:["#c42d36","rgb(196, 45, 54)","Stopped"]};
    for (const preset of combos) {
      await page.selectOption("#preset",preset);
      for (const camera of ["Three-quarter","Feet close-up","Side"]) {
        await lab.getByLabel("Camera").selectOption(camera);
        for (const seq of [1,41,260]) {
          const name=preset+"-"+String(seq).padStart(3,"0")+"-"+({"Three-quarter":"default","Feet close-up":"feet","Side":"side"}[camera])+".png";
          const status=await page.evaluate(({preset,seq})=>{
            const data=JSON.parse(document.querySelector("#replay-data").textContent);
            const id=data.presets.find(p=>p.id===preset).comparison;
            const i=data.runs[id].cycles.findIndex(s=>s.seq===seq);
            if(i<0) throw Error("Cycle absent: "+seq);
            const input=document.querySelector("#cycle");
            input.value=i; input.dispatchEvent(new Event("input"));
            const c=data.runs[id].cycles[i];return {left:c.left_status,right:c.right_status};
          },{preset,seq});
          await lab.scrollIntoViewIfNeeded();
          await page.evaluate(()=>new Promise(resolve=>requestAnimationFrame(()=>requestAnimationFrame(resolve))));
          const read=await lab.evaluate(el=>el.readSceneVisibility());
          assert.equal(read.seq,seq);assert.equal(read.camera,camera);
          if(camera==="Three-quarter") assert.equal(read.azimuth_deg,45);
          if(camera==="Side") {
            assert.equal(read.azimuth_deg,0);
            assert.equal(read.elevation_deg,0);
          }
          assert.equal(await lab.locator(".lab-corners").count(),0);
          const fault=lab.locator(".lab-fault");
          assert.equal(await fault.isVisible(),seq===41 && preset!=="tradeoff");
          if(seq===41 && preset==="kill-left") assert.equal(await fault.innerText(),"Left ankle controller stopped. Supervisor takes over.");
          const row={preset,screenshot:name,...read};
          for(const [side,part] of Object.entries(row.sides)) {
            const issues=[], [ring,bar,word]=colors[status[side]];
            part.recorded_state=status[side];
            if(part.ring_color!==ring || part.tag_bar!==bar || !part.tag.text.endsWith(word)) issues.push("state cue");
            if(part.arrow_color!=="#f9fafb" || part.arrow_outline!=="#22272a") issues.push("force arrow palette");
            if(!part.tag.visible) issues.push("foot tag");
            if(!part.force.every(x=>x.visible)) issues.push("force arrow");
            if(!part.rim.every(x=>x.visible)) issues.push("ankle ring");
            if(part.obstructions.length) issues.push("rail or frame across leg");
            if(issues.length) visibility.failures.push({preset,camera,seq,side,issues});
          }
          visibility.cases.push(row);
          await lab.screenshot({path:path.join(directory,name)});
          result.screenshots.push(name);
        }
      }
    }
    await fs.writeFile(path.join(directory,"t35-visibility.json"),JSON.stringify(visibility,null,2)+"\n");
    assert.equal(visibility.cases.length,36);
    assert.deepEqual(visibility.failures,[]);
    await page.selectOption("#preset","kill-left");
    // At quarter speed the transfer lasts long enough to observe all two seconds.
    await page.locator("#speed").selectOption("0.25");
    result.fault_pulse=await lab.evaluate(async el=>{
      const radii=()=>Object.fromEntries(Object.entries(el.readSceneVisibility().sides)
        .map(([key,part])=>[key,part.ring_radius_m]));
      const caption=el.querySelector(".lab-fault"), before=radii();
      document.querySelector("#play").click();
      const start=performance.now(), samples=[];
      while(performance.now()-start<2400) {
        await new Promise(resolve=>setTimeout(resolve,90));
        samples.push({ms:performance.now()-start,caption:!caption.hidden,...radii()});
      }
      document.querySelector("#play").click();
      return {before,samples};
    });
    const pulse=result.fault_pulse, active=pulse.samples.filter(p=>p.caption);
    assert.ok(active.length && active.at(-1).ms>=1650 && active.at(-1).ms<2300);
    assert.ok(pulse.samples.some(p=>p.left>pulse.before.left*1.05));
    assert.ok(pulse.samples.every(p=>p.right===pulse.before.right));
    assert.equal(pulse.samples.at(-1).left,pulse.before.left);
    assert.equal(pulse.samples.at(-1).caption,false);
    await page.locator("#speed").selectOption("1");
    await lab.getByLabel("Camera").selectOption("Three-quarter");
    await lab.getByLabel("Engineering overlay").uncheck();
    assert.equal(await lab.locator(".lab-labels").isVisible(),false);
    await lab.getByLabel("Engineering overlay").check();
    await lab.getByLabel("Cinematic").check();
    const camera=lab.getByLabel("Camera"), speed=page.locator("#speed");
    await camera.focus();
    await camera.press("End");
    assert.equal(await camera.inputValue(),"Feet close-up");
    await camera.press("Home");
    await lab.locator("canvas").focus();
    await lab.locator("canvas").press("ArrowLeft");
    await speed.focus();
    await speed.press("End");
    assert.equal(await speed.inputValue(),"0.25");
    await speed.press("ArrowUp");
    assert.equal(await speed.inputValue(),"0.5");
    await speed.press("Home");
    await lab.getByLabel("Engineering overlay").press("Space");
    assert.equal(await lab.locator(".lab-labels").isVisible(),false);
    await lab.getByLabel("Engineering overlay").press("Space");
    await page.locator("#play").press("Enter");
    assert.equal(await page.locator("#play").textContent(),"Pause transfer");
    await page.locator("#play").press("Enter");
    result.keyboard="PASS";
    await page.locator("#cycle").press("Home");
    await lab.scrollIntoViewIfNeeded();
    // Count completed WebGL renders within real-time 1x playback, excluding startup and the terminal frame.
    result.performance=await page.evaluate(async()=>{
      const view=document.querySelector("#recorded-lab");
      const first=view.renderCount;
      document.querySelector("#play").click();
      const start=performance.now();
      await new Promise(resolve=>setTimeout(resolve,1800));
      const elapsed=performance.now()-start, frames=view.renderCount-first;
      if(document.querySelector("#play").textContent.startsWith("Pause")) document.querySelector("#play").click();
      const canvas=view.querySelector("canvas"), gl=canvas.getContext("webgl2") || canvas.getContext("webgl");
      const debug=gl.getExtension("WEBGL_debug_renderer_info");
      return {frames,elapsed_ms:elapsed,fps:1000*frames/elapsed,canvas_px:[canvas.width,canvas.height],
        renderer:debug ? gl.getParameter(debug.UNMASKED_RENDERER_WEBGL) : gl.getParameter(gl.RENDERER)};
    });
    result.page_bytes=(await fs.stat(path.join(root,"site/index.html"))).size;
    assert.ok(result.page_bytes<6000000);
    result.recorded_stop=await checkRecordedStop(page,base);
    assert.deepEqual(errors,[]);
  } finally { await browser.close(); }
  const fallback=await chromium.launch({...options,args:["--disable-webgl"]});
  try {
    const page=await fallback.newPage({viewport:{width:390,height:844}});
    await page.goto(new URL("compare.html",url).href);
    await page.locator('#recorded-lab[data-mode="planar"]').waitFor();
    await page.locator("#cycle").press("End");
    assert.equal(await page.locator("#ankle-poses svg").count(),2);
    assert.equal(await page.locator("#ankle-poses").isVisible(),true);
    assert.match(await page.locator(".lab-scope").innerText(),/28\.5 kg \(280 N\)/);
    assert.equal(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth),true);
    await shot(page,"webgl-disabled");
    await page.goto(url);
    await page.frameLocator("#recording").locator('#recorded-lab[data-mode="planar"]').waitFor();
    await shot(page,"webgl-disabled-landing");
    result.fallback="PASS";
  } finally { await fallback.close(); }
  console.log(JSON.stringify(result,null,2));
  await fs.writeFile(path.join(directory,"browser-results.json"),JSON.stringify(result,null,2)+"\n");
  assert.ok(result.performance.fps>=30,"Measured "+result.performance.fps.toFixed(1)+" rendered FPS");
}
run().catch(error=>{console.error(error);process.exitCode=1;});
