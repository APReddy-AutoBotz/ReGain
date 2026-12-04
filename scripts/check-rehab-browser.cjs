// Real rendered transforms, native replay fidelity, mobile, software WebGL and 2D fallback.
const assert = require("node:assert/strict");
const fs = require("node:fs/promises");
const path = require("node:path");
const {gunzipSync} = require("node:zlib");
const {chromium} = require("playwright");
const root = path.resolve(__dirname, "..");
async function run() {
  const [url, directory] = process.argv.slice(2);
  if (!url || !directory) throw Error("Usage: node check-rehab-browser.cjs PUBLIC_URL OUTPUT_DIR");
  await fs.mkdir(directory,{recursive:true});
  const qa = JSON.parse(gunzipSync(await fs.readFile(path.join(root,"evidence/final/20261204-poses/t32-reference.json.gz"))));
  const options = {channel:process.env.REGAIN_BROWSER || "msedge",headless:true};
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
    await embedded.locator(".lab-left").getByText(/N/).waitFor();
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
    await page.selectOption("#preset","kill-left");
    const lab=page.locator("#recorded-lab");
    for(const camera of ["Three-quarter","Feet close-up"]) {
      await lab.getByLabel("Camera").selectOption(camera);
      for(const key of ["Home","fault","End"]) {
        const slider=page.locator("#cycle");
        if(key==="fault") await page.selectOption("#preset","kill-left");
        else await slider.press(key);
        const position=(await page.locator("#position").textContent()).split(" ")[0];
        await lab.scrollIntoViewIfNeeded();
        await lab.screenshot({path:path.join(directory,"left-"+position+"-"+(camera==="Three-quarter"?"default":"feet")+".png")});
        result.screenshots.push("left-"+position+"-"+(camera==="Three-quarter"?"default":"feet")+".png");
      }
    }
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
      return {frames,elapsed_ms:elapsed,fps:1000*frames/elapsed};
    });
    result.page_bytes=(await fs.stat(path.join(root,"site/index.html"))).size;
    assert.ok(result.page_bytes<6000000);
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
    assert.equal(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth),true);
    await shot(page,"webgl-disabled");
    result.fallback="PASS";
  } finally { await fallback.close(); }
  console.log(JSON.stringify(result,null,2));
  await fs.writeFile(path.join(directory,"browser-results.json"),JSON.stringify(result,null,2)+"\n");
  assert.ok(result.performance.fps>=30,"Measured "+result.performance.fps.toFixed(1)+" rendered FPS");
}
run().catch(error=>{console.error(error);process.exitCode=1;});
