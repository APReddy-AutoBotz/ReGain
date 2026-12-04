// Exercise the visitor's controls, compare actual canvas pixels and readouts, and verify the evidence link.
const assert = require("node:assert/strict");
const path = require("node:path");
const fs = require("node:fs/promises");
const {gunzipSync} = require("node:zlib");
const {chromium} = require("playwright");

async function main() {
  const [url, out] = process.argv.slice(2);
  const browser = await chromium.launch({channel:process.env.REGAIN_BROWSER || "msedge",
    args:process.platform==="linux" ? ["--enable-unsafe-swiftshader"] : []});
  try {
    const page = await browser.newPage({viewport:{width:1152,height:850}, reducedMotion:"reduce"});
    const errors = [];
    page.on("pageerror", e => errors.push(e.message));
    const warnings = [], consoleMessages = [];
    page.on("console", m => {
      consoleMessages.push({type:m.type(),text:m.text(),location:m.location()});
      if (m.type()==="error") errors.push(m.text());
      if (m.type()==="warning") warnings.push(m.text());
    });
    const ready = async () => {
      await page.waitForFunction(() => document.querySelector("#play")?.disabled === false ||
        document.querySelector("#status")?.textContent.includes("could not"));
      assert.ok(await page.locator("#play").isEnabled(), errors.join("\n") || "Physics failed to load");
    };
    const jump = async (value) => {
      await page.locator("#timeline").fill(String(value));
      assert.equal(await page.locator("#clock").textContent(),(value/100).toFixed(2)+" s");
    };
    const readings = () => page.locator("#readouts tr").evaluateAll(rows =>
      rows.map(r => Array.from(r.querySelectorAll("td"),td => td.textContent)));
    const scene = async () => {
      const view = page.locator('#browser-lab[data-mode="3d"] canvas');
      if (await view.isVisible()) return (await view.screenshot()).toString("base64");
      return page.locator("#trial-view").evaluate(c => c.toDataURL());
    };
    await page.goto(url);
    assert.equal(await page.locator("h1").innerText(),"When one ankle's controller fails, the other foot takes the load.");
    assert.equal(await page.locator(".provenance").innerText(),"Recorded native QNX 8.0 run");
    assert.equal(await page.locator(".metric").innerText(),"+35.0 N");
    assert.equal((await page.locator(".load-change").innerText()).replace(/\s+/g," "),
      "+35.0 N under the right foot, about 12.5% of body weight.");
    assert.equal(await page.locator(".finding dt").last().innerText(),"Left ankle controller stopped");
    assert.equal(await page.locator(".runtime").innerText(),
      "Runs in your browser. Same portable policies and guards; not the QNX kernel; MuJoCo 3.6.1 here, 3.3.7 in the native runs.");
    assert.equal(await page.locator("#qnx article").count(),3);
    const checkRecordingFit=async () => {
      await page.waitForFunction(() => {
        const frame=document.querySelector("#recording").contentWindow;
        const doc=frame.document.documentElement, control=frame.document.querySelector("#cycle");
        return control && control.getBoundingClientRect().bottom<=frame.innerHeight &&
          doc.scrollHeight<=frame.innerHeight+1 && doc.scrollWidth<=frame.innerWidth+1;
      });
    };
    await checkRecordingFit();
    await page.setViewportSize({width:390,height:844});
    const mobileSummary=await page.locator(".summary").boundingBox(), mobileView=await page.locator("#recording").boundingBox();
    assert.ok(mobileSummary.y+mobileSummary.height <= mobileView.y+1 && mobileView.y<844);
    assert.ok(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth));
    await checkRecordingFit();
    const scope=page.frameLocator("#recording").locator(".lab-scope");
    await scope.getByText(/28\.5 kg \(280 N\)/).waitFor();
    const mobileScope=await scope.boundingBox();
    assert.ok(mobileScope.y+mobileScope.height<=844,"The mass label below both plates must fit on the first mobile screen");
    await page.setViewportSize({width:1152,height:850});
    await page.getByRole("link",{name:"Open the interactive transfer"}).click();await ready();
    assert.equal(await page.locator("#play").innerText(),"Play transfer");
    await jump(35);
    assert.ok((await readings()).every(([a,b]) => a===b));
    await jump(84);
    const interrupted = await readings(), interruptedImage = await scene();
    assert.ok(interrupted[0][0] !== interrupted[0][1], "Stopped left ankle angle must diverge");
    assert.ok(interrupted[3][0] !== interrupted[3][1], "Opposite foot force must diverge");
    assert.ok(interrupted[5][1] !== "0.000", "Other ankle is still driven");
    assert.equal(interrupted[4][1],"0.000");
    const archive=path.resolve(__dirname,"../evidence/v2/20261201-stage-d/faults/two-f-kill-left-1.jsonl.gz");
    const recorded=JSON.parse(gunzipSync(await fs.readFile(archive)).toString().split("\n")[84]).observation;
    // This one matched instant checks units, foot identity, contact projection and controller wiring.
    for (const [i,side] of ["left","right"].entries()) {
      assert.ok(Math.abs(parseFloat(interrupted[i][1])-recorded[side].position_rad*180/Math.PI)<0.02);
      assert.ok(Math.abs(parseFloat(interrupted[i+2][1])-recorded[side].resultant_force_n)<0.15);
    }
    if (out) {await fs.mkdir(out,{recursive:true});await page.screenshot({path:path.join(out,"motion-desktop.png")});}
    await page.locator("#fault").selectOption("none");await ready();await jump(84);
    assert.ok((await readings()).every(([a,b]) => a===b));
    assert.notEqual(await scene(),interruptedImage);
    for (const direction of ["left-to-right","right-to-left"]) {
      await page.locator("#direction").selectOption(direction);await ready();
      for (const fault of ["left","right","both"]) {
        await page.locator("#fault").selectOption(fault);await ready();
        await page.locator("#when").fill("90");
        await page.waitForFunction(() => document.querySelector("#when-value").textContent==="0.90 s" &&
          document.querySelector("#timeline").value==="110" && !document.querySelector("#play").disabled);
        await jump(84);assert.ok((await readings()).every(([a,b]) => a===b));
        await jump(140);
        const after=await readings();
        if (fault!=="right") assert.equal(after[4][1],"0.000");
        if (fault!=="left") assert.equal(after[5][1],"0.000");
        assert.ok(after.slice(0,2).some(([a,b]) => a!==b));
        await page.locator("#when").fill("40");
        await page.waitForFunction(() => document.querySelector("#timeline").value==="60");
      }
    }
    await jump(73);
    await page.locator("#interrupt").click();await ready();
    assert.equal(await page.locator("#when-value").textContent(),"0.73 s");
    await page.locator("#play").click();
    await page.waitForFunction(() => Number(document.querySelector("#timeline").value)>95);
    await page.locator("#play").click();
    await page.locator("#timeline").focus();await page.keyboard.press("End");
    assert.equal(await page.locator("#clock").textContent(),"2.60 s");
    await page.locator("#play").click();
    await page.waitForFunction(() => Number(document.querySelector("#timeline").value)<10);
    await page.locator("#play").click();
    await page.setViewportSize({width:390,height:844});
    assert.ok(await page.evaluate(() => document.documentElement.scrollWidth<=innerWidth));
    if (out) await page.screenshot({path:path.join(out,"motion-mobile.png"),fullPage:true});
    await page.getByRole("link",{name:"Recorded QNX runs"}).click();
    await page.locator("#peaks").filter({hasText:" N"}).waitFor();
    assert.equal(await page.locator("#preset option:checked").innerText(),"Left ankle controller stopped");
    assert.equal(await page.locator("#difference").innerText(),"+35.0 N under the right foot, about 12.5% of body weight.");
    assert.match(await page.locator("#explanation").innerText(),/policy process/);
    assert.match(await page.locator("#peaks").innerText(),/234\.8 N → 269\.8 N/);
    const angles=page.locator("#ankle-poses");
    const initial=await angles.textContent();
    await page.locator("#cycle").fill("84");
    assert.notEqual(await angles.textContent(),initial);
    assert.ok((await angles.textContent()).includes(interrupted[0][1]));
    await page.locator("#preset").selectOption("tradeoff");
    assert.match(await angles.innerText(),/Local control/);
    await page.getByRole("link",{name:"Interactive simulation"}).click();
    await ready();
    await page.getByRole("link",{name:"Ankle sensor loss and passive brake"}).click();
    await ready();
    const sensorLoss = {
      load: await page.locator("#load-detail").innerText(),
      peakRotation: await page.locator("#peak-travel").innerText(),
      peakDifference: await page.locator("#peak-gap").innerText()
    };
    assert.match(sensorLoss.load, /262\.5 N vertically/);
    assert.equal(sensorLoss.peakRotation,"2.35°");
    assert.equal(sensorLoss.peakDifference,"0.45°");
    assert.match(await page.locator("#peak-detail").innerText(), /428 ms/);
    assert.ok(await page.evaluate(() => document.documentElement.scrollWidth<=innerWidth));
    // Numerical references from scripts/reference-sensor-loss.py with MuJoCo 3.3.7.
    await jump(119);
    assert.ok((await readings()).every(([a,b]) => a===b));
    await jump(120);
    const onset=await readings(), onsetImage=await scene();
    assert.equal(onset[0][0],onset[0][1]);assert.equal(onset[0][1],"5.50°");
    assert.deepEqual(onset.slice(4,6).map(pair=>pair[1]),["Drive off","Drive off"]);
    assert.equal(await page.locator("#delta-angle").innerText(),"0.00°");
    await jump(150);
    const passive=await readings();
    assert.notEqual(passive[0][0],passive[0][1]);
    assert.notEqual(await scene(),onsetImage);
    assert.equal(await page.locator("#timeline").getAttribute("max"),"170");
    if (out) {
      await page.screenshot({path:path.join(out,"sensor-loss-mobile.png"),fullPage:true});
      await page.setViewportSize({width:1152,height:850});
      await page.screenshot({path:path.join(out,"sensor-loss-desktop.png"),fullPage:true});
    }
    assert.ok(await page.evaluate(() => document.documentElement.scrollWidth<=innerWidth));
    await page.locator("#torso-load").selectOption("50");await ready();
    assert.equal(await page.locator("#peak-gap").innerText(),"0.74°");
    assert.match(await page.locator("#load-detail").innerText(),/313\.1 N vertically/);
    await page.locator("#direction").selectOption("left-to-right");await ready();
    await page.locator("#torso-load").selectOption("25");await ready();
    await page.locator("#when").fill("40");
    await page.waitForFunction(() => document.querySelector("#timeline").max==="90" && !document.querySelector("#play").disabled);
    assert.equal(await page.locator("#peak-travel").innerText(),"7.49°");
    assert.equal(await page.locator("#peak-gap").innerText(),"2.42°");
    await jump(90);await page.locator("#play").click();
    await page.waitForFunction(() => Number(document.querySelector("#timeline").value)<10);
    await page.locator("#play").click();
    await jump(60);
    await page.locator("#interrupt").click();await ready();
    assert.equal(await page.locator("#when-value").textContent(),"0.60 s");
    assert.equal(await page.locator("#timeline").getAttribute("max"),"110");
    await page.getByLabel("Exploratory comparison").selectOption("ankle-brake");await ready();
    assert.equal(await page.locator("#advanced").getAttribute("open"),null);
    const peakPair = () => page.locator("#brake-stats dd").allTextContents();
    const brakePeaks = await peakPair();
    assert.deepEqual(brakePeaks,["2.35°","1.87°","-0.48°"]);
    assert.match(await page.locator("#load-detail").innerText(),/262\.5 N vertically/);
    await jump(119);
    assert.ok((await readings()).every(([a,b]) => a===b));
    await jump(120);
    const brakeOnset = await readings();
    assert.ok(brakeOnset.slice(0,-1).every(([a,b]) => a===b));
    assert.deepEqual(brakeOnset.slice(4,6),[["Drive off","Drive off"],["Drive off","Drive off"]]);
    assert.deepEqual(brakeOnset.at(-1),["0 N·m","4 N·m"]);
    await jump(150);
    const braked = await readings();
    assert.notEqual(braked[0][0],braked[0][1]);
    assert.deepEqual(braked.slice(4,6),brakeOnset.slice(4,6));
    if (out) {
      await page.setViewportSize({width:1152,height:850});
      await page.screenshot({path:path.join(out,"brake-desktop.png"),fullPage:true});
    }
    await page.setViewportSize({width:390,height:844});
    assert.ok(await page.evaluate(() => document.documentElement.scrollWidth<=innerWidth));
    if (out) await page.screenshot({path:path.join(out,"brake-mobile.png"),fullPage:true});
    const brakeImage = await scene();
    await page.locator("#brake-limit").selectOption("0");await ready();await jump(150);
    assert.deepEqual(await peakPair(),["2.35°","2.35°","0.00°"]);
    assert.ok((await readings()).every(([a,b]) => a===b));
    assert.notEqual(await scene(),brakeImage);
    await page.locator("#brake-limit").selectOption("2");await ready();
    await page.locator("#torso-load").selectOption("50");await ready();
    assert.deepEqual(await peakPair(),["2.04°","1.69°","-0.36°"]);
    await page.locator("#brake-limit").selectOption("8");await ready();
    await page.locator("#direction").selectOption("left-to-right");await ready();
    await page.locator("#torso-load").selectOption("25");await ready();
    await page.locator("#when").fill("40");
    await page.waitForFunction(() => document.querySelector("#timeline").max==="90" && !document.querySelector("#play").disabled);
    assert.deepEqual(await peakPair(),["7.49°","6.09°","-1.39°"]);
    assert.match(await page.locator("#load-detail").innerText(),/244\.8 N vertically/);
    await page.goto(new URL("?experiment=ankle-brake&delay=200",url).href);await ready();
    assert.equal(new URL(page.url()).pathname,new URL("exploratory.html",url).pathname);
    assert.ok(await page.locator("#advanced").evaluate(details=>details.open));
    const delay = async ms => {
      await page.locator("#brake-delay").fill(String(ms));
      await page.waitForFunction(value=>document.querySelector("#trial-title").textContent===value+" ms delay" &&
        !document.querySelector("#play").disabled, ms);
    };
    assert.equal(await page.locator("#brake-reference").inputValue(),"immediate");
    const delayPeaks=await peakPair();
    assert.deepEqual(delayPeaks,["1.87°","2.18°","+0.31°"]);
    assert.match(await page.locator("#load-detail").innerText(),/262\.5 N vertically/);
    assert.match(await page.locator("#delay-detail").innerText(),/1\.40 s.*-1\.58°/);
    await jump(119);assert.ok((await readings()).every(([a,b])=>a===b));
    await jump(120);
    assert.deepEqual((await readings()).slice(4,6),brakeOnset.slice(4,6));
    assert.deepEqual((await readings()).at(-1),["4 N·m","0 N·m"]);
    await jump(139);const waiting=await readings();
    assert.notEqual(waiting[0][0],waiting[0][1]);
    assert.deepEqual(waiting.at(-1),["4 N·m","0 N·m"]);
    assert.match(await page.locator("#status").innerText(),/waiting until 1\.40 s/);
    const waitingScene=await scene();
    await jump(140);assert.deepEqual((await readings()).at(-1),["4 N·m","4 N·m"]);
    assert.match(await page.locator("#status").innerText(),/Selected brake engaged/);
    assert.notEqual(await scene(),waitingScene);
    if (out) await page.screenshot({path:path.join(out,"delay-mobile.png"),fullPage:true});
    assert.ok(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth));
    await page.setViewportSize({width:1152,height:850});
    if (out) await page.screenshot({path:path.join(out,"delay-desktop.png"),fullPage:true});
    await delay(0);await jump(145);
    assert.ok((await readings()).every(([a,b])=>a===b));
    assert.deepEqual(await peakPair(),["1.87°","1.87°","0.00°"]);
    await delay(500);await jump(169);
    assert.deepEqual((await readings()).at(-1),["4 N·m","0 N·m"]);
    await jump(170);assert.deepEqual((await readings()).at(-1),["4 N·m","4 N·m"]);
    assert.deepEqual(await peakPair(),["1.87°","2.35°","+0.48°"]);
    await page.locator("#brake-reference").selectOption("off");await ready();
    assert.deepEqual(await peakPair(),["2.35°","2.35°","0.00°"]);
    assert.match(await page.locator("#delay-detail").innerText(),/end of observation.*\+0\.48°/);
    await delay(200);await jump(139);
    assert.ok((await readings()).every(([a,b])=>a===b));
    await jump(140);
    assert.ok((await readings()).slice(0,-1).every(([a,b])=>a===b));
    await jump(145);assert.notEqual(...(await readings())[0]);
    await page.locator("#brake-limit").selectOption("0");await ready();
    assert.deepEqual(await peakPair(),["2.35°","2.35°","0.00°"]);
    assert.match(await page.locator("#delay-detail").innerText(),/brake is off/);
    await page.goto(new URL("?experiment=ankle-brake&delay=100&rise=200",url).href);await ready();
    const rise = async ms => {
      await page.locator("#brake-rise").fill(String(ms));
      await page.waitForFunction(n => document.querySelector("#trial-title").textContent===n+" ms rise" &&
        !document.querySelector("#play").disabled, ms);
    };
    const risePeaks=await peakPair();
    assert.equal(await page.locator("#brake-reference").inputValue(),"step");
    assert.deepEqual(risePeaks,["2.01°","2.11°","+0.10°"]);
    assert.match(await page.locator("#load-detail").innerText(),/262\.5 N vertically/);
    assert.match(await page.locator("#delay-detail").innerText(),/Full strength is reached at 1\.50 s/);
    await jump(129);assert.ok((await readings()).every(([a,b])=>a===b));
    await jump(130);const riseOnset=await readings();
    assert.ok(riseOnset.slice(0,-1).every(([a,b])=>a===b));
    assert.deepEqual(riseOnset.at(-1),["4 N·m","0 N·m"]);
    assert.deepEqual(riseOnset.slice(4,6),brakeOnset.slice(4,6));
    await jump(140);const halfStrength=await readings();
    assert.deepEqual(halfStrength.at(-1),["4 N·m","2 N·m"]);
    assert.notEqual(...halfStrength[0]);
    assert.match(await page.locator("#status").innerText(),/building strength/);
    if (out) await page.screenshot({path:path.join(out,"rise-desktop.png"),fullPage:true});
    await page.setViewportSize({width:390,height:844});
    assert.ok(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth));
    if (out) await page.screenshot({path:path.join(out,"rise-mobile.png"),fullPage:true});
    await jump(149);assert.deepEqual((await readings()).at(-1),["4 N·m","3.8 N·m"]);
    await jump(150);assert.deepEqual((await readings()).at(-1),["4 N·m","4 N·m"]);
    await rise(0);await jump(146);
    assert.deepEqual(await peakPair(),["2.01°","2.01°","0.00°"]);
    assert.ok((await readings()).every(([a,b])=>a===b));
    await rise(500);await jump(170);
    assert.deepEqual(await peakPair(),["2.01°","2.19°","+0.18°"]);
    assert.deepEqual((await readings()).at(-1),["4 N·m","3.2 N·m"]);
    assert.match(await page.locator("#delay-detail").innerText(),/end of observation.*3\.2 N·m of 4 N·m/);
    await page.locator("#brake-reference").selectOption("off");await ready();
    assert.match(await page.locator("#delay-detail").innerText(),/same delay.*2\.01°.*\+0\.18°/);
    await page.locator("#brake-limit").selectOption("0");await ready();
    assert.deepEqual(await peakPair(),["2.35°","2.35°","0.00°"]);
    await page.getByLabel("Brake comparison preset").selectOption("profiles");await ready();
    assert.equal(await page.locator("#brake-profile").inputValue(),"early");
    assert.equal(await page.locator("#brake-reference").inputValue(),"late");
    const shapePeaks = await peakPair();
    assert.deepEqual(shapePeaks,["2.17°","2.07°","-0.10°"]);
    assert.match(await page.locator("#load-detail").innerText(),/262\.5 N vertically/);
    await jump(130);assert.ok((await readings()).every(([a,b])=>a===b));
    await jump(140);const earlyLate=await readings();
    assert.deepEqual(earlyLate.at(-1),["1 N·m","3 N·m"]);
    assert.notEqual(...earlyLate[0]);
    assert.deepEqual(earlyLate.slice(4,6),brakeOnset.slice(4,6));
    assert.ok(await page.locator("#capacity-figure").isVisible());
    const curveImage = () => page.locator("#capacity-history").evaluate(c=>c.toDataURL());
    const curves=await curveImage();
    assert.ok(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth));
    if (out) await page.screenshot({path:path.join(out,"profiles-mobile.png"),fullPage:true});
    await page.locator("#brake-profile").selectOption("linear");await ready();await jump(140);
    assert.deepEqual((await readings()).at(-1),["1 N·m","2 N·m"]);
    assert.deepEqual(await peakPair(),["2.17°","2.11°","-0.06°"]);
    assert.notEqual(await curveImage(),curves);
    await page.locator("#brake-profile").selectOption("late");await ready();await jump(145);
    assert.ok((await readings()).every(([a,b])=>a===b));
    assert.deepEqual(await peakPair(),["2.17°","2.17°","0.00°"]);
    await page.locator("#brake-reference").selectOption("early");await ready();await jump(150);
    assert.deepEqual((await readings()).at(-1),["4 N·m","4 N·m"]);
    assert.deepEqual(await peakPair(),["2.07°","2.17°","+0.10°"]);
    await page.setViewportSize({width:1152,height:850});
    if (out) await page.screenshot({path:path.join(out,"profiles-desktop.png"),fullPage:true});
    await page.locator("#brake-rise").fill("0");
    await page.waitForFunction(()=>document.querySelector("#delay-detail").textContent.includes("zero rise time"));
    await jump(146);assert.ok((await readings()).every(([a,b])=>a===b));
    assert.deepEqual(await peakPair(),["2.01°","2.01°","0.00°"]);
    const midpointUrl=new URL("?experiment=ankle-brake&delay=100&rise=200&mid=65&refmid=35",url);
    await page.goto(midpointUrl.href);await ready();
    const midpointPeaks=await peakPair();
    assert.deepEqual(midpointPeaks,["2.14°","2.08°","-0.06°"]);
    assert.match(await page.locator("#load-detail").innerText(),/262\.5 N vertically/);
    await jump(130);assert.ok((await readings()).every(([a,b])=>a===b));
    await jump(140);const midpointRows=await readings();
    assert.deepEqual(midpointRows.at(-1),["1.4 N·m","2.6 N·m"]);
    assert.deepEqual(midpointRows.slice(4,6),brakeOnset.slice(4,6));
    assert.notEqual(...midpointRows[0]);
    assert.match(await page.locator("#capacity-caption").innerText(),/\+200 ms.*2\.6 N·m selected and 1\.4 N·m reference/);
    if (out) await page.screenshot({path:path.join(out,"midpoint-desktop.png"),fullPage:true});
    await page.setViewportSize({width:390,height:844});
    assert.ok(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth));
    const midpointCurve=await curveImage(), midpointPose=await scene();
    if (out) await page.screenshot({path:path.join(out,"midpoint-mobile.png"),fullPage:true});
    await jump(149);assert.ok((await readings()).at(-1).every(v=>parseFloat(v)<4));
    await jump(150);assert.deepEqual((await readings()).at(-1),["4 N·m","4 N·m"]);
    const midpoint = async (arm,pct) => {
      const reference=arm==="reference";
      await page.locator(reference ? "#reference-midpoint" : "#brake-midpoint").fill(String(pct));
      await page.waitForFunction(([id,n])=>document.getElementById(id).textContent===n+"% at halfway" &&
        !document.querySelector("#play").disabled,[reference ? "base-title" : "trial-title",pct]);
    };
    await midpoint("selected",35);await jump(140);
    assert.ok((await readings()).every(([a,b])=>a===b));
    assert.deepEqual(await peakPair(),["2.14°","2.14°","0.00°"]);
    assert.notEqual(await curveImage(),midpointCurve);
    assert.notEqual(await scene(),midpointPose);
    await midpoint("reference",65);
    assert.deepEqual(await peakPair(),["2.08°","2.14°","+0.06°"]);
    await page.locator("#brake-reference").selectOption("early");await ready();
    await midpoint("selected",75);await jump(145);
    assert.ok((await readings()).every(([a,b])=>a===b));
    assert.deepEqual(await peakPair(),["2.07°","2.07°","0.00°"]);
    await midpoint("reference",1);
    await page.locator("#brake-midpoint").focus();await page.keyboard.press("End");
    await page.waitForFunction(()=>document.querySelector("#trial-title").textContent==="99% at halfway");
    await jump(140);assert.deepEqual((await readings()).at(-1),["0.04 N·m","3.96 N·m"]);
    await page.locator("#brake-limit").selectOption("8");await ready();await jump(140);
    assert.deepEqual((await readings()).at(-1),["0.08 N·m","7.92 N·m"]);
    await page.locator("#torso-load").selectOption("25");await ready();
    assert.match(await page.locator("#load-detail").innerText(),/additional torso load 25 N/);
    await jump(130);assert.ok((await readings()).every(([a,b])=>a===b));
    await page.locator("#brake-delay").fill("500");
    await page.waitForFunction(()=>document.querySelector("#capacity-caption").textContent.includes("beyond"));
    assert.equal((await peakPair())[2],"0.00°");
    await page.locator("#brake-rise").fill("0");
    await page.waitForFunction(()=>document.querySelector("#delay-detail").textContent.includes("zero rise time"));
    assert.ok(await page.locator("#brake-midpoint").isDisabled());
    assert.equal((await peakPair())[2],"0.00°");
    await page.locator("#brake-limit").selectOption("0");await ready();
    assert.equal((await peakPair())[2],"0.00°");
    await page.goto(new URL("?experiment=ankle-brake&rise=200",url).href);await ready();
    await page.locator("#brake-profile").selectOption("custom");await ready();
    assert.equal(await page.locator("#brake-reference").inputValue(),"linear");
    assert.equal((await peakPair())[2],"0.00°");
    await page.getByLabel("Brake comparison preset").selectOption("quarters");await ready();
    assert.ok(await page.getByRole("slider",{name:"At 25% of the rise Selected"}).isEnabled());
    const quarterPeaks=await peakPair();
    assert.deepEqual(quarterPeaks,["2.11°","2.09°","-0.02°"]);
    assert.match(await page.locator("#load-detail").innerText(),/262\.5 N vertically/);
    await jump(130);assert.ok((await readings()).every(([a,b])=>a===b));
    const quarterCapacities=[];
    for (const at of [135,140,145,150]) {await jump(at);quarterCapacities.push((await readings()).at(-1));}
    assert.deepEqual(quarterCapacities,[["1 N·m","1.6 N·m"],["2 N·m","2 N·m"],["3 N·m","3 N·m"],["4 N·m","4 N·m"]]);
    await jump(140);
    const quarterAngles=(await readings())[0], quarterPose=await scene();
    assert.notEqual(...quarterAngles);
    assert.ok(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth));
    if (out) await page.screenshot({path:path.join(out,"quarters-mobile.png"),fullPage:true});
    const setQuarter=async (id,pct,title) => {
      await page.locator("#"+id).fill(String(pct));
      await page.waitForFunction(([arm,text])=>document.getElementById(arm+"-title").textContent===text &&
        !document.querySelector("#play").disabled,[id.startsWith("ref") ? "base" : "trial",title]);
    };
    await setQuarter("q25",25,"25 / 50 / 75%");
    assert.equal(await page.locator("#clock").textContent(),"1.40 s");
    assert.deepEqual(await peakPair(),["2.11°","2.11°","0.00°"]);
    assert.ok((await readings()).every(([a,b])=>a===b));
    assert.notEqual(await scene(),quarterPose);
    await setQuarter("q75",90,"25 / 50 / 90%");
    const lateQuarterPeaks=await peakPair();
    assert.deepEqual(lateQuarterPeaks,["2.11°","2.11°","<0.01° less"]);
    assert.ok((await readings()).every(([a,b])=>a===b));
    await jump(145);assert.deepEqual((await readings()).at(-1),["3 N·m","3.6 N·m"]);
    await setQuarter("ref75",90,"25 / 50 / 90%");
    assert.ok((await readings()).every(([a,b])=>a===b));
    assert.equal((await peakPair())[2],"0.00°");
    await setQuarter("ref25",40,"40 / 50 / 90%");
    await jump(135);assert.deepEqual((await readings()).at(-1),["1.6 N·m","1 N·m"]);
    await page.setViewportSize({width:1152,height:850});
    if (out) await page.screenshot({path:path.join(out,"quarters-desktop.png"),fullPage:true});
    await setQuarter("shared-mid",30,"25 / 30 / 90%");
    assert.equal(await page.locator("#ref25").inputValue(),"30");
    await jump(140);assert.deepEqual((await readings()).at(-1),["1.2 N·m","1.2 N·m"]);
    await page.locator("#q75").focus();await page.keyboard.press("Home");
    await page.waitForFunction(()=>document.querySelector("#trial-title").textContent==="25 / 30 / 30%");
    await jump(145);assert.deepEqual((await readings()).at(-1),["3.6 N·m","1.2 N·m"]);
    await page.locator("#brake-limit").selectOption("0");await ready();
    assert.equal((await peakPair())[2],"0.00°");
    assert.ok(await page.locator("#q25").isDisabled());
    await page.locator("#brake-limit").selectOption("4");await ready();
    await page.locator("#brake-rise").fill("0");
    await page.waitForFunction(()=>document.querySelector("#delay-detail").textContent.includes("zero rise time"));
    assert.ok(await page.locator("#q75").isDisabled());
    assert.equal((await peakPair())[2],"0.00°");
    await page.goto(new URL("?experiment=ankle-brake&shape=quarters&delay=480&rise=100&mid=65&q25=55&q75=90",url).href);
    await ready();await jump(170);
    assert.deepEqual((await readings()).at(-1),["0.8 N·m","1.76 N·m"]);
    assert.match(await page.locator("#delay-detail").innerText(),/end of observation/);
    // A 10 ms rise puts the quarter landmarks between displayed frames.
    const shortestRise=await page.evaluate(async () => {
      const worker=new Worker("./worker.js",{type:"module"});
      try {
        const data=await new Promise((resolve,reject)=>{
          worker.onmessage=e=>resolve(e.data);worker.onerror=e=>reject(Error(e.message));
          worker.postMessage({id:1,direction:"left-to-right",device:{lossCycle:120,loadN:25,brakeNm:8,delayMs:20,riseMs:10,
            profile:"custom",brakeReference:"custom",midpointPct:30,referenceMidpointPct:30,
            quarters:{selected:[1,99],reference:[30,30]}}});
        });
        if (data.error) throw Error(data.error);
        return {selected:data.trial[123].capacitySubsteps,reference:data.baseline[123].capacitySubsteps,
          peakDeg:data.measurement.excursion*180/Math.PI,referencePeakDeg:data.measurement.referenceExcursion*180/Math.PI};
      } finally {worker.terminate();}
    });
    assert.deepEqual(shortestRise.selected,[0.08,2.4,7.92,8]);
    assert.deepEqual(shortestRise.reference,[2.4,2.4,2.4,8]);
    assert.ok(Math.abs(shortestRise.peakDeg-0.51824446)<0.0001);
    assert.ok(Math.abs(shortestRise.referencePeakDeg-0.50423547)<0.0001);
    const archiveText=await fs.readFile(path.join(__dirname,"../docs/24-exploratory-ankle-brake.md"),"utf8");
    const oldLinks=[...archiveText.matchAll(/\]\(https:\/\/apreddy-autobotz\.github\.io\/ReGain\/(\?[^)]+)\)/g)].map(match=>match[1]);
    assert.equal(new Set(oldLinks).size,7);
    for (const search of oldLinks) {
      await page.goto(new URL(search,url).href);await ready();
      const resolved=new URL(page.url()), params=resolved.searchParams;
      assert.equal(resolved.pathname,new URL("exploratory.html",url).pathname);
      assert.equal(resolved.search,search);
      assert.equal(await page.locator("#device-comparison").inputValue(),params.get("experiment"));
      for (const [key,control] of [["delay","brake-delay"],["rise","brake-rise"],["profile","brake-profile"],
        ["against","brake-reference"],["mid","brake-midpoint"],["refmid","reference-midpoint"],["shape","rise-preset"]]) {
        if (params.has(key)) assert.equal(await page.locator("#"+control).inputValue(),params.get(key));
      }
    }
    assert.deepEqual(errors,[]);
    assert.deepEqual(consoleMessages,[]);
    console.log(JSON.stringify({browser:browser.version(),status:"PASS",oldLinks,at_s:0.84,
      left_angle_deg:interrupted[0],right_resultant:interrupted[3],sensorLoss,brakePeaks,delayPeaks,risePeaks,shapePeaks,
      midpointPeaks,halfwayCapacity:midpointRows.at(-1),quarterPeaks,quarterCapacities,lateQuarterPeaks,shortestRise,errors,warnings,consoleMessages},null,2));
  } finally { await browser.close(); }
}
main().catch(e => {console.error(e);process.exitCode=1;});
