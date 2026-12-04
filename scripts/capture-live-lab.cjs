// Capture only an ordinary native workbench run on the prepared local target.
const fs=require("node:fs/promises");
const path=require("node:path");
const assert=require("node:assert/strict");
const {chromium}=require("playwright");
async function capture() {
  const [url,out]=process.argv.slice(2);
  if(new URL(url).hostname!=="127.0.0.1" || !out) throw Error("Expected loopback workbench URL and output directory");
  const browser=await chromium.launch({channel:process.env.REGAIN_BROWSER || "msedge"});
  try {
    const page=await browser.newPage({viewport:{width:1440,height:990}});
    await page.goto(url);
    const health=await (await page.request.get(new URL("/api/health",url).href)).json();
    assert.equal(health.online,true);
    assert.equal(health.os,"QNX");
    await page.selectOption("#roles","two-prosthesis");
    await page.selectOption("#arm","X2");
    await page.selectOption("#direction","right-to-left");
    await page.selectOption("#offset","0");
    await page.selectOption("#degraded","true");
    await page.click("#start");
    await page.waitForFunction(()=>document.querySelector("#scene-mode").textContent==="LIVE · QNX TARGET" &&
      parseInt(document.querySelector("#progress").textContent)>200 && document.querySelector("#live-lab").dataset.mode==="3d",
      null,{timeout:45000});
    const read=sel=>page.locator(sel).textContent();
    const observed={source:await read("#scene-mode"),progress:await read("#progress"),left:await read("#left-state"),right:await read("#right-state")};
    await fs.mkdir(out,{recursive:true});
    await page.screenshot({path:path.join(out,"live-workbench.png")});
    await page.waitForFunction(()=>document.querySelector("#state").textContent==="Completed",null,{timeout:45000});
    const run=await (await page.request.get(new URL("/api/live",url).href)).json();
    assert.equal(run.status,"completed");
    const receipt={health,observed,id:run.id,status:run.status,samples:run.samples.length,steps:run.steps,
      last_decisions:run.samples.at(-1).joints,config:run.config};
    await fs.writeFile(path.join(out,"live-workbench.json"),JSON.stringify(receipt,null,2)+"\n");
    console.log(JSON.stringify(receipt,null,2));
  } finally { await browser.close(); }
}
capture().catch(e=>{console.error(e);process.exitCode=1;});
