// Verify the browser viewport against the pre-existing solver's joints and loads.
const assert = require("node:assert/strict");
const {chromium} = require("playwright");
const browserOptions = require("./browser-options.cjs");

async function main() {
  const url = new URL("transfer.html", process.argv[2]).href;
  const options = browserOptions;
  const browser = await chromium.launch(options);
  try {
    const page = await browser.newPage({reducedMotion:"reduce", viewport:{width:1280,height:720}});
    const errors = [], consoleMessages = [];
    page.on("pageerror", e=>errors.push(e.message));
    page.on("console", line=>consoleMessages.push({type:line.type(),text:line.text(),location:line.location()}));
    await page.goto(url);
    await page.waitForFunction(()=>!document.querySelector("#timeline").disabled);
    const result = await page.evaluate(async () => {
      const host = document.querySelector("#browser-lab");
      if (host.dataset.mode!=="3d") throw Error("Expected a rendered browser simulation");
      const worker = new Worker("./worker.js",{type:"module"});
      let expected;
      try {
        expected = await new Promise((resolve,reject) => {
          worker.onerror = reject;
          worker.onmessage = e=>e.data.error ? reject(Error(e.data.error)) : resolve(e.data);
          worker.postMessage({id:1,direction:"right-to-left",stops:[Number(document.querySelector("#when").value)+1,null]});
        });
      } finally { worker.terminate(); }
      const length=expected.trial.length, last=length-1, fault=expected.trial.findIndex(f=>f.status.includes(5));
      const cycles=[...new Set([...Array.from({length:50},(_,i)=>Math.round(i*last/49)),fault-1,fault])];
      const details={cycles, endpoints_m:0, force_magnitude_n:0, force_vector_n:0, vertical_force_n:0, contact_origin_m:0};
      for (const arm of ["baseline","trial"]) {
        const select=document.querySelector("#scene-arm"); select.value=arm; select.dispatchEvent(new Event("change"));
        for (const index of cycles) {
          const el=document.querySelector("#timeline"); el.value=index; el.dispatchEvent(new Event("input"));
          const frame=expected[arm][index], ref=frame.pose, scene=host.readSceneGeometry();
          const pairs={torso:ref.torso};
          for (const [i,side] of ["left","right"].entries()) {
            const [hip,knee,ankle,heel,toe]=ref.legs[i];
            pairs[side+"_thigh"]=[knee,hip]; pairs[side+"_leg"]=[ankle,knee]; pairs[side+"_foot"]=[heel,toe];
            const shown=scene.forces[side], point=ref.contacts[side].point;
            if (Boolean(shown.point)!==Boolean(point)) throw Error("Contact origin visibility differs");
            if (point) details.contact_origin_m=Math.max(details.contact_origin_m,Math.hypot(shown.point[0]-point[0],shown.point[1]-point[1]));
            details.force_magnitude_n=Math.max(details.force_magnitude_n,Math.abs(Math.hypot(...shown.force)-frame.force[i]));
            details.force_vector_n=Math.max(details.force_vector_n,Math.hypot(...shown.force.map((f,k)=>f-ref.contacts[side].force[k])));
            details.vertical_force_n=Math.max(details.vertical_force_n,Math.abs(shown.force[2]-frame.normal[i]));
            const state=host.querySelector('.lab-foot-tag[data-side="'+side+'"]').dataset.state;
            if (state!==({2:"APPROVED",4:"STOP",5:"DEGRADED_APPROVED"})[frame.status[i]] && (state || frame.status[i]!==null))
              throw Error("Rendered status differs at "+index);
          }
          for (const [name,endpoints] of Object.entries(pairs)) {
            for (const [i,position] of endpoints.entries()) {
              const actual=scene.endpoints[name][i];
              details.endpoints_m=Math.max(details.endpoints_m,Math.hypot(actual[0]-position[0],actual[1]-position[2]));
            }
          }
        }
      }
      return {...details, source:host.querySelector(".lab-source").textContent, arms:2, fault};
    });
    assert.match(result.source,/Browser simulation/);
    assert.ok(result.endpoints_m<0.001 && result.contact_origin_m<0.001);
    assert.ok(result.force_magnitude_n<1e-9 && result.force_vector_n<1e-9 && result.vertical_force_n<1e-9);
    await page.setViewportSize({width:390,height:844});
    assert.ok(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth));
    const fallback = await chromium.launch({...options, args:["--disable-webgl"]});
    try {
      const planar = await fallback.newPage({reducedMotion:"reduce", viewport:{width:390,height:844}});
      planar.on("pageerror", e=>errors.push(e.message));
      await planar.goto(url);
      await planar.waitForFunction(()=>!document.querySelector("#timeline").disabled);
      assert.equal(await planar.locator("#browser-lab").getAttribute("data-mode"),"planar");
      assert.ok(await planar.locator("#trial-view").isVisible());
      await planar.locator("#timeline").fill("84");
      assert.equal(await planar.locator("#clock").innerText(),"0.84 s");
      assert.match(await planar.locator("#status").innerText(),/Left controller interrupted/);
    } finally { await fallback.close(); }
    assert.deepEqual(errors,[]);
    assert.deepEqual(consoleMessages,[]);
    console.log(JSON.stringify({status:"PASS", browser:browser.version(), ...result, mobile_width_px:390, webgl_disabled:"planar", errors, consoleMessages},null,2));
  } finally { await browser.close(); }
}
main().catch(error=>{console.error(error);process.exitCode=1;});
