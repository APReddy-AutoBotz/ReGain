// QA only. Use the Playwright installation already used for workbench acceptance.
const assert = require("node:assert/strict");
const fs = require("node:fs/promises");
const path = require("node:path");
const {pathToFileURL} = require("node:url");
const {chromium} = require("playwright");

async function run() {
  const [server, out] = process.argv.slice(2);
  if (!server || !out) throw Error("Usage: node check-replay-browser.cjs WORKBENCH_URL OUTPUT_DIR");
  const browser = await chromium.launch({channel: process.env.REGAIN_BROWSER || "msedge", headless: true,
    args:process.platform==="linux" ? ["--enable-unsafe-swiftshader"] : []});
  try {
    const context = await browser.newContext({viewport:{width:1152,height:840}});
    const page = await context.newPage();
    const errors = [], warnings = [], consoleMessages = [];
    page.on("pageerror", error => errors.push(error.message));
    page.on("console", line => {
      consoleMessages.push({type:line.type(),text:line.text(),location:line.location()});
      if (line.type() === "error") errors.push(line.text());
      if (line.type() === "warning") warnings.push(line.text());
    });
    const scope="Simulated planar model, 28.5 kg (280 N). Body shape and sideways spacing are illustrative. Support shown as a harness.";
    await page.goto(server);
    assert.equal(await page.locator("#title").innerText(),"Weight shift");
    assert.equal(await page.locator(".viewport h2").innerText(),"Weight shift");
    await page.locator("#live-lab .lab-scope").getByText(scope,{exact:true}).waitFor();
    await page.getByRole("link", {name:"Compare a failure"}).click();
    assert.equal(new URL(page.url()).pathname, "/replay");
    await page.locator("#peaks").waitFor();
    assert.match(await page.locator("#peaks").innerText(), /234\.8 N → 269\.8 N/);
    await page.getByRole("link",{name:"Return to workbench"}).waitFor();
    await page.locator("#recorded-lab .lab-scope").getByText(scope,{exact:true}).waitFor();
    const requests=[];
    page.on("request", req => {if (/^https?:/i.test(req.url())) requests.push(req.url());});
    await context.setOffline(true);
    await page.goto(pathToFileURL(path.resolve(__dirname,"../site/index.html")).href);
    await page.locator("#charts svg").first().waitFor();
    assert.equal(await page.locator("#title").innerText(),"Left ankle controller stopped");
    assert.equal(await page.locator("#difference").innerText(),"+35.0 N under the right foot, about 12.5% of body weight.");
    assert.equal(await page.locator("#recorded-lab .lab-scope").innerText(),scope);
    const choices=await page.locator("#preset option").evaluateAll(options=>options.map(o=>o.value));
    assert.equal(choices.length,4);
    await fs.mkdir(out,{recursive:true});
    await page.screenshot({path:path.join(out,"replay-desktop.png")});
    await page.setViewportSize({width:390,height:844});
    await page.screenshot({path:path.join(out,"replay-mobile.png")});
    for (const choice of choices) {
      await page.getByLabel("Recorded comparison").selectOption(choice);
      const expected=await page.locator("#replay-data").evaluate((el,id)=>{
        const data=JSON.parse(el.textContent), pair=data.presets.find(p=>p.id===id);
        return [data.runs[pair.baseline],data.runs[pair.comparison]];
      },choice);
      const range=page.getByRole("slider",{name:"Inspect cycle"});
      await range.focus();
      for (const [key,at] of [["Home",0],["ArrowRight",1],["End",expected[0].cycles.length-1],["ArrowLeft",expected[0].cycles.length-2]]) {
        await range.press(key);
        assert.equal(Number(await range.inputValue()),at);
        const cells=await page.locator("#values tr").allTextContents();
        const cycle=expected[1].cycles[at];
        assert.match(await range.getAttribute("aria-valuetext"),new RegExp("Cycle "+cycle.seq+","));
        assert.ok(cells[0].includes(cycle.left_normal_n.toFixed(4)));
        assert.ok(cells[5].includes(cycle.right_status));
        assert.ok(cells[6].includes(cycle.support_x_n.toFixed(4)));
      }
      assert.equal(await page.evaluate(()=>document.documentElement.scrollWidth<=window.innerWidth),true);
      assert.equal(await page.locator("#charts h3").count(),4);
      assert.equal(await page.locator("#sources code").count(),await page.locator("#sources a").count());
    }
    await page.emulateMedia({media:"print"});
    const pdf=await page.pdf({format:"A4"});
    assert.ok(pdf.length>1000 && pdf.toString("ascii",0,4)==="%PDF");
    assert.deepEqual(requests,[]);
    assert.deepEqual(errors,[]);
    assert.deepEqual(consoleMessages,[]);
    console.log(JSON.stringify({status:"PASS",browser:browser.version(),presets:choices,offline_http_requests:requests.length,
      keyboard:["Home","ArrowRight","End","ArrowLeft"],mobile_width_px:390,printed_pdf_bytes:pdf.length,
      workbench_route:"/replay",scope,browser_errors:errors,browser_warnings:warnings,consoleMessages},null,2));
  } finally { await browser.close(); }
}
run().catch(e=>{console.error(e);process.exitCode=1;});
