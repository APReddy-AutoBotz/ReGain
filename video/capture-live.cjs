// Capture two actual application windows simultaneously through Windows Graphics Capture.
const fs=require("node:fs/promises");
const path=require("node:path");
const {spawn,spawnSync}=require("node:child_process");
const {once}=require("node:events");
const {createHash}=require("node:crypto");
const assert=require("node:assert/strict");
const {chromium}=require("playwright");
const root=path.resolve(__dirname,"..");
const py=process.env.REGAIN_PYTHON || path.resolve(root,"../.venv/Scripts/python.exe");
const sleep=ms=>new Promise(done=>setTimeout(done,ms));
const hash=b=>createHash("sha256").update(b).digest("hex");
async function main(){
  const [url,take]=process.argv.slice(2);
  if(!/^http:\/\/127\.0\.0\.1:\d+\/$/.test(url)||!/^take-[0-9]+$/.test(take)) throw Error("Expected loopback URL and take number");
  const base=path.join(__dirname,"takes"), folder=path.join(base,take);
  await fs.mkdir(base,{recursive:true});await fs.mkdir(folder); // Never overwrite a take.
  const receipt={take,started_utc:new Date().toISOString(),status:"FAIL",events:[]};
  let ctx,encoder,terminal,exited,begun=false;
  try{
    const perf=spawnSync("powershell.exe",["-NoProfile","-Command",
      "$os=Get-CimInstance Win32_OperatingSystem; [pscustomobject]@{cpu_percent=(Get-CimInstance Win32_Processor|Measure-Object LoadPercentage -Average).Average; free_kib=$os.FreePhysicalMemory; total_kib=$os.TotalVisibleMemorySize}|ConvertTo-Json -Compress"],{encoding:"utf8",windowsHide:true});
    receipt.host=JSON.parse(perf.stdout);
    const profile=path.join(root,"runs","video-browser-"+take);
    ctx=await chromium.launchPersistentContext(profile,{channel:"msedge",headless:false,viewport:null,
      args:["--app="+url,"--window-size=1490,1110","--window-position=0,0","--force-device-scale-factor=1",
        "--no-first-run","--hide-crash-restore-bubble","--disable-notifications","--force-color-profile=srgb"]});
    let page;
    for(let i=0;i<80&&!page;i++){page=ctx.pages().find(p=>p.url().startsWith(url));if(!page)await sleep(100);}
    assert.ok(page,"App-mode workbench window absent");
    const health=await (await page.request.get(url+"api/health")).json();assert.equal(health.online,true);
    const current=await (await page.request.get(url+"api/live")).json();
    if(current.status!=="idle"){
      assert.ok(["completed","stopped","failed"].includes(current.status),"Another operator is using the workbench");
      await page.locator("#reset").click();await page.waitForFunction(()=>document.querySelector("#state").textContent==="Idle");
    }
    await page.selectOption("#roles","two-prosthesis");await page.selectOption("#arm","X2");
    await page.selectOption("#direction","right-to-left");await page.selectOption("#offset","0");
    await page.selectOption("#degraded","true");assert.equal(await page.inputValue("#policy-budget"),"50");
    // The captured browser window contains only the original application. Match its OS window by PID.
    const cdp=await ctx.newCDPSession(page);
    const browser=ctx.browser();
    let browserPid;
    if(browser){
      const remote=await browser.newBrowserCDPSession();
      browserPid=(await remote.send("SystemInfo.getProcessInfo")).processInfo.find(p=>p.type==="browser").id;
    }
    const target=await cdp.send("Browser.getWindowForTarget");
    await cdp.send("Browser.setWindowBounds",{windowId:target.windowId,bounds:{left:0,top:0,width:1470,height:1120}});
    const dimensions=await page.evaluate(()=>({inner:[innerWidth,innerHeight],outer:[outerWidth,outerHeight],dpr:devicePixelRatio}));
    receipt.browser_dimensions=dimensions;
    const hwnd=spawnSync(py,["-B",path.join(__dirname,"window-handle.py"),String(browserPid||0)],{encoding:"utf8",windowsHide:true});
    if(hwnd.status!==0) throw Error("Cannot identify the isolated Edge app window: "+hwnd.stderr);
    const app=Number(hwnd.stdout.trim());assert.ok(app);
    const launcher=spawn("wt.exe",["-w","new","new-tab","--title","ReGain guest console "+take,
      "--suppressApplicationTitle",py,"-B",path.join(__dirname,"guest-console.py"),folder],{stdio:"ignore",windowsHide:false});
    launcher.on("error",err=>console.error(err.message));
    let guest;
    for(let i=0;i<220&&!guest;i++){try{guest=JSON.parse(await fs.readFile(path.join(folder,"console.json")));}catch{await sleep(150);}}
    assert.ok(guest?.hwnd,"Live guest console did not open");assert.ok(guest.stdout.includes("QNX 8.0.0 x86pc"));
    terminal=guest.pid;
    const visible=spawnSync(py,["-B",path.join(__dirname,"window-handle.py"),"--terminal",take],{encoding:"utf8",windowsHide:true});
    if(visible.status!==0) throw Error("Cannot identify the capture-only terminal window");
    const consoleWindow=Number(visible.stdout.trim());
    const cap=(handle)=>"gfxcapture=hwnd="+handle+":capture_cursor=0:capture_border=0:max_framerate=60,hwdownload,format=bgra";
    // Crop the title bar/resize edges, never a desktop or a different application.
    const top=Math.max(50,dimensions.outer[1]-dimensions.inner[1]+4);
    const graph=cap(app)+",crop=iw-20:ih-"+(top+12)+":10:"+top+",scale=1480:1080:force_original_aspect_ratio=decrease,pad=1480:1080:0:0:color=0x132524[work];"+
      cap(consoleWindow)+",crop=310:85:2:53,scale=422:-2,pad=440:1080:16:108:color=0x132524[guest];"+
      "[work][guest]hstack=inputs=2,showinfo=checksum=0,fps=30,setsar=1,format=yuv420p";
    const raw=path.join(folder,"raw.mkv"),log=path.join(folder,"raw-encoder.log");
    encoder=spawn("ffmpeg",["-hide_banner","-loglevel","info","-nostats","-progress","pipe:1","-stats_period","0.25",
      "-filter_complex",graph,"-c:v","libx264","-threads","4","-preset","ultrafast","-crf","15","-profile:v","high",raw],
      {stdio:["pipe","pipe","pipe"],windowsHide:true});
    exited=once(encoder,"close");
    let stderr="",progress="",frame=0;encoder.stderr.on("data",b=>{stderr+=b;});encoder.on("close",()=>fs.writeFile(log,stderr));
    encoder.stdout.on("data",b=>{progress+=b;const hits=[...progress.matchAll(/^frame=(\d+)/gm)];if(hits.length)frame=Number(hits.at(-1)[1]);});
    for(let i=0;i<110&&frame<3&&encoder.exitCode===null;i++)await sleep(120);
    if(frame<3) throw Error("No frames from both application windows: "+stderr.slice(-800));
    const event=(action)=>receipt.events.push({action,recorded_frame:frame,wall_utc:new Date().toISOString()});
    event("capture-ready");await sleep(1500);
    await page.locator("#start").click();begun=true;event("start-click");
    // Keep the genuine viewport and supervisor visible when operating controls below the fold.
    await page.locator(".view-head").evaluate(el=>window.scrollTo(0,el.getBoundingClientRect().top+window.scrollY-8));
    await page.waitForFunction(()=>document.querySelector("#scene-mode").textContent==="LIVE · QNX TARGET" &&
      parseInt(document.querySelector("#progress").textContent)>0,null,{timeout:45000});
    event("live-interval");await sleep(12900);
    await page.locator("#stop-left").evaluate(el=>{if(el.disabled)throw Error("Stop left unavailable");el.click();});event("stop-left-click");
    await page.locator("#live-lab .lab-camera").selectOption("Feet close-up");event("feet-camera");
    await page.waitForFunction(()=>["Completed","Stopped","Failed"].includes(document.querySelector("#state").textContent),null,{timeout:65000});
    const run=await (await page.request.get(url+"api/live")).json();
    const download=page.waitForEvent("download");await page.locator("#export-live").evaluate(el=>el.click());
    await (await download).saveAs(path.join(folder,"export.zip"));
    receipt.session=run.id;receipt.terminal=run.status;receipt.manifest=run.manifest;
    receipt.steps=run.steps;receipt.native_events=run.events.filter(e=>e.kind==="policy_killed");
    assert.equal(run.status,"completed");assert.equal(run.steps,1040);assert.equal(run.manifest.transport,"stdio");
    assert.ok(receipt.native_events.some(e=>e.joint==="left"));
    assert.ok(run.samples.every(s=>s.joints.right_ankle.status==="APPROVED"));
    assert.ok(run.samples.some(s=>s.joints.left_ankle.status==="DEGRADED_APPROVED" && s.joints.left_ankle.command===0));
    event("completed");await sleep(5000);
    encoder.stdin.write("q\n");const [code]=await exited;assert.equal(code,0);
    await fs.writeFile(path.join(folder,"raw-progress.txt"),progress);
    receipt.raw_sha256=hash(await fs.readFile(raw));receipt.export_sha256=hash(await fs.readFile(path.join(folder,"export.zip")));
    receipt.ffprobe=JSON.parse(spawnSync("ffprobe",["-v","error","-count_frames","-show_entries",
      "stream=width,height,r_frame_rate,nb_read_frames:format=duration","-of","json",raw],{encoding:"utf8"}).stdout);
    receipt.status="CAPTURED";console.log(take,receipt.session,receipt.ffprobe);
  }catch(e){receipt.error=e.message;throw e;}
  finally{
    if(encoder&&encoder.exitCode===null){encoder.stdin.write("q\n");await Promise.race([exited,sleep(5000)]);if(encoder.exitCode===null)encoder.kill();}
    if(ctx&&begun&&!receipt.export_sha256){
      const page=ctx.pages().find(p=>p.url().startsWith(url));
      if(page)try{const run=await (await page.request.get(url+"api/live")).json();
        if(run.id){const exp=await page.request.get(url+"export/live.zip");if(exp.ok())await fs.writeFile(path.join(folder,"export.zip"),await exp.body());}
      }catch{}
    }
    if(ctx)await ctx.close();if(terminal)try{process.kill(terminal);}catch{}
    receipt.ended_utc=new Date().toISOString();await fs.writeFile(path.join(folder,"receipt.json"),JSON.stringify(receipt,null,2)+"\n");
  }
}
main().catch(e=>{console.error(e.message);process.exitCode=1;});
