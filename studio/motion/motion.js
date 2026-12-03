import {presetMidpoints} from "./solver.js";

const el = id => document.getElementById(id);
const palette = ["#71e1c0","#f8bb79"];
const sides = ["Left","Right"];
const radiansToDegrees = 180 / Math.PI;
const deg = (value,digits=2) => (value*radiansToDegrees).toFixed(digits)+"°";
const signedDeg = (value,digits=2) => (value>0 ? "+" : "")+deg(value,digits);
const torqueLimit = value => Number(value.toFixed(2))+" N·m";
const seconds = cycle => (cycle / 100).toFixed(2) + " s";
const reduced = matchMedia("(prefers-reduced-motion: reduce)");
const query = new URLSearchParams(location.search);
const experiment = query.get("experiment");
const compareBrake = experiment === "ankle-brake";
const quarterMode = compareBrake && ["quarters","smooth"].includes(query.get("shape"));
const profileNames = {linear:"Even rise",early:"Faster at the start",late:"Faster at the end"};
const midpointParam = key => /^[1-9]\d?$/.test(query.get(key)) ? Number(query.get(key)) : null;
const selectedMid = midpointParam("mid"), referenceMid = midpointParam("refmid");
const profilePreset = compareBrake && (Object.hasOwn(profileNames,query.get("profile")) || selectedMid!==null || referenceMid!==null);
const sensorLoss = compareBrake || experiment === "sensor-loss";
const activeLink = quarterMode ? "quarters-link" : profilePreset ? "profiles-link" : compareBrake ? "brake-link" : sensorLoss ? "loss-link" : "control-link";
el(activeLink).setAttribute("aria-current","page");
if (sensorLoss) {
  document.title="Ankle sensor loss · ReGain Research Studio";
  el("heading").textContent="Ankle sensor loss";
  el("question").textContent="How far does the loaded left ankle rotate if its sensor goes silent?";
  el("controller-settings").hidden=true; el("device-settings").hidden=false;
  el("loss-summary").hidden=false;
  el("pose-deltas").hidden=false;
  el("base-title").textContent=el("base-column").textContent="Sensor reporting";
  el("trial-title").textContent=el("trial-column").textContent="Sensor loss";
  el("when-label").textContent="Lose signal at";el("interrupt").textContent="Lose signal at playhead";
  Object.assign(el("when"),{min:"20",max:"210",value:"120"});
}
if (compareBrake) {
  document.title="Ankle brake · ReGain Research Studio";
  el("heading").textContent="Ankle brake";
  el("question").textContent="How far does the loaded ankle rotate while its brake builds strength?";
  if (quarterMode) {el("brake-delay").value=100;el("brake-rise").value=200;}
  for (const [key,reference] of [["delay","immediate"],["rise","step"]]) {
    const ms=query.get(key);
    if (/^\d{1,3}$/.test(ms) && Number(ms)<=500 && Number(ms)%10===0) {
      el("brake-"+key).value=ms;
      el("brake-reference").value=reference;
    }
  }
  if (quarterMode) {
    el("quarter-comparison").value=query.get("shape");
    el("profile-settings").hidden=true;el("quarter-settings").hidden=false;
    el("shared-mid").value=selectedMid ?? 50;
    setQuarterBounds();
    for (const id of ["q25","q75","ref25","ref75"]) {
      const percent=midpointParam(id);
      if (percent!==null) el(id).value=percent;
    }
  } else if (profilePreset) {
    document.title="Brake profiles · ReGain Research Studio";
    el("heading").textContent="Brake profiles";
    el("question").textContent="With the same load and timing, does building brake strength earlier change ankle rotation?";
    el("brake-profile").value=Object.hasOwn(profileNames,query.get("profile")) ? query.get("profile") : "linear";
    el("brake-reference").value=Object.hasOwn(profileNames,query.get("against")) ? query.get("against") : "linear";
    if (selectedMid!==null) {el("brake-profile").value="custom";el("brake-midpoint").value=selectedMid;}
    if (referenceMid!==null) {el("brake-reference").value="custom";el("reference-midpoint").value=referenceMid;}
  }
  el("brake-settings").hidden=false;
  el("sensor-stats").hidden=true;
  el("brake-stats").hidden=false;
  el("loss-title").textContent="Peak ankle rotation in the first 0.50 s";
  el("delay-detail").hidden=false;
  el("assumption").textContent="Both runs switch off both ankle motors at sensor loss. The selected profile controls how much braking torque is available during the rise. A 0 ms rise applies full capacity at once. The joint can still slip. The comparison uses the same load, support and prescribed hip and knee motion.";
  if (quarterMode) showQuarterComparison();
}
let result, wanted = 0, position = 0, playing = false, lastTime, request;
let session, pending = false, queued, focusAfterChange = false;

function draw(canvas, frame) {
  const rect = canvas.getBoundingClientRect(), w = rect.width, h = rect.height;
  const ratio = Math.min(devicePixelRatio || 1, 2);
  if (canvas.width !== Math.round(w*ratio) || canvas.height !== Math.round(h*ratio)) {
    canvas.width = Math.round(w*ratio); canvas.height = Math.round(h*ratio);
  }
  const ctx = canvas.getContext("2d");
  ctx.setTransform(ratio,0,0,ratio,0,0);
  ctx.clearRect(0,0,w,h);
  const scale = Math.min(h / 1.83, w / 1.1);
  const project = ([x,y,z]) => [w*.5 + scale*(.86*x - .78*y), h*.91 - scale*(z + .15*y)];
  function stroke(a,b,color,width) {
    ctx.beginPath();ctx.moveTo(...a);ctx.lineTo(...b);ctx.strokeStyle=color;
    ctx.lineWidth=width;ctx.lineCap="round";ctx.stroke();
  }
  for (let line=-8; line<=8; line++) {
    const x=line*.12;
    stroke(project([x,-.4,0]),project([x,.4,0]),"#375155",1);
  }
  for (let line=-3; line<=3; line++) {
    const y=line*.12;
    stroke(project([-1,y,0]),project([1,y,0]),"#375155",1);
  }
  const {torso, legs} = frame.pose;
  function joint(p, radius, fill, border) {
    ctx.beginPath();ctx.arc(...p,radius,0,2*Math.PI);ctx.fillStyle=fill;ctx.fill();
    ctx.lineWidth=1.5;ctx.strokeStyle=border;ctx.stroke();
  }
  stroke(...torso.map(project),"#92a4a6",scale*.13);
  for (const side of [0,1]) {
    const [hip,knee,ankle,heel,toe] = legs[side].map(project);
    const color=palette[side];
    stroke(hip,knee,"#162e32",scale*.095);
    stroke(hip,knee,color,scale*.073);
    stroke(knee,ankle,"#142b2f",scale*.08);
    stroke(knee,ankle,color,scale*.048);
    stroke(heel,toe,"#142b2f",scale*.10);
    stroke(heel,toe,color,scale*.075);
    joint(knee,scale*.036,"#233d41",color);
    joint(ankle,scale*.030,color,"#153237");
    if (frame.status[side] === 5 || (side===0 && frame.silent)) {
      ctx.beginPath();ctx.setLineDash([3,3]);ctx.strokeStyle="#fff";ctx.lineWidth=2;
      ctx.arc(...ankle,scale*.08,0,2*Math.PI);ctx.stroke();ctx.setLineDash([]);
      if (side===0 && frame.brakeNm>0) {
        const [x,y]=ankle, r=scale*.052;
        ctx.strokeStyle="#fff";ctx.lineWidth=2;
        ctx.strokeRect(x-r,y-r,2*r,2*r);
      }
    }
  }
}

const rows = [
  ...sides.map((s,i) => [s+" ankle angle", f => deg(f.angles[i],result.measurement?.smoothRise ? 4 : 2)]),
  ...sides.map((s,i) => [s+" foot resultant force", f => f.force[i].toFixed(1)+" N"]),
  ...sides.map((s,i) => [s+" ankle command", f => f.commands[i] === null ? "Drive off" : f.commands[i].toFixed(3)]),
  ["Horizontal support force", f => f.support.toFixed(1)+" N"],
  ...(compareBrake ? [["Available left brake capacity", f => torqueLimit(f.brakeNm)]] : [])
].map(([label,format]) => {
  const row = el("readouts").insertRow(), th = document.createElement("th");
  th.scope="row";th.textContent=label;row.append(th);
  return {format, cells:[row.insertCell(), row.insertCell()]};
});

const footMeters = ["base-load","trial-load"].map(id => sides.map(side => {
  const row=document.createElement("div"), name=document.createElement("span");
  const meter=document.createElement("meter"), value=document.createElement("b");
  row.className="load";name.textContent=side+" foot";meter.max=400;
  meter.setAttribute("aria-label",side+" foot resultant force in newtons");
  row.append(name,meter,value);el(id).append(row);
  return {meter,value};
}));

function canvasInPixels(canvas) {
  const w=canvas.clientWidth, h=canvas.clientHeight, ratio=Math.min(devicePixelRatio || 1,2);
  if (canvas.width!==Math.round(w*ratio) || canvas.height!==Math.round(h*ratio)) {
    canvas.width=Math.round(w*ratio);canvas.height=Math.round(h*ratio);
  }
  const ctx=canvas.getContext("2d");
  ctx.setTransform(ratio,0,0,ratio,0,0);ctx.clearRect(0,0,w,h);
  return {ctx,w,h};
}

function drawHistory(reference, trial, m, at, capacity=false) {
  const samplesPerStep=capacity ? m.capacitySamplesPerStep : 1;
  const {ctx,w,h}=canvasInPixels(el(capacity ? "capacity-history" : "angle-history"));
  const lines=[reference,trial].map(frames => {
    const postLoss=frames.slice(m.lossCycle+1);
    if (capacity) return [frames[m.lossCycle].brakeNm,...postLoss.flatMap(f=>f.capacitySubsteps)];
    return [0,...postLoss.flatMap(f=>f.leftSubsteps.map(angle=>(angle-m.angleAtLoss)*radiansToDegrees))];
  });
  const low=Math.floor(Math.min(...lines[0],...lines[1],0));
  const high=capacity ? Math.max(1,m.brakeNm) : Math.max(low+1,Math.ceil(Math.max(...lines[0],...lines[1],0)));
  const x=i => 35+i/200*(w-50), y=v => 9+(high-v)/(high-low)*(h-32);
  ctx.font="11px system-ui";ctx.fillStyle="#3b5450";
  if (m.brakeNm>0 && m.riseMs>0 && m.delayMs<500) {
    const start=x(m.delayMs/2.5), end=x(Math.min(500,m.delayMs+m.riseMs)/2.5);
    ctx.fillStyle="#e4eff6";ctx.fillRect(start,9,end-start,h-32);
    ctx.strokeStyle="#527387";ctx.beginPath();ctx.moveTo(end,9);ctx.lineTo(end,h-23);ctx.stroke();
    ctx.fillStyle="#3b5450";
  }
  if (m.brakeNm>0 && m.delayMs>0) {
    const edge=x(m.delayMs/2.5);
    ctx.fillStyle="#fbefd9";ctx.fillRect(x(0),9,edge-x(0),h-32);
    ctx.strokeStyle="#88642d";ctx.beginPath();ctx.moveTo(edge,9);ctx.lineTo(edge,h-23);ctx.stroke();
    ctx.fillStyle="#3b5450";
  }
  for (const tick of new Set([low,0,high])) {
    ctx.fillText(tick+(capacity ? "" : "°"),2,y(tick)+4);
    ctx.strokeStyle="#dae2dd";ctx.beginPath();ctx.moveTo(x(0),y(tick));ctx.lineTo(x(200),y(tick));ctx.stroke();
  }
  ctx.fillText("Loss",x(0),h-4);ctx.fillText("+0.50 s",w-49,h-4);
  lines.forEach((points,i) => {
    ctx.strokeStyle=i ? "#13785f" : "#596b6a";ctx.lineWidth=2;ctx.setLineDash(i ? [] : [5,4]);
    ctx.beginPath();points.forEach((v,j) => {
      const sampleX=x(j/samplesPerStep);
      if (!j) ctx.moveTo(sampleX,y(v));
      else {
        if (capacity && !m.riseMs && v!==points[j-1]) ctx.lineTo(sampleX,y(points[j-1]));
        ctx.lineTo(sampleX,y(v));
      }
    });
    ctx.stroke();
  });
  ctx.setLineDash([]);
  if (capacity && m.riseMs>0 && m.brakeNm>0) {
    for (const fraction of (m.quarters ? [.25,.5,.75] : [.5])) {
      const j=(m.delayMs+m.riseMs*fraction)/2.5;
      if (j>200) continue;
      ctx.strokeStyle="#596b6a";ctx.beginPath();ctx.arc(x(j),y(lines[0][j*samplesPerStep]),5,0,2*Math.PI);ctx.stroke();
      ctx.fillStyle="#13785f";ctx.beginPath();ctx.arc(x(j),y(lines[1][j*samplesPerStep]),3,0,2*Math.PI);ctx.fill();
    }
  }
  if (at>=m.lossCycle) {
    const j=(at-m.lossCycle)*4;
    ctx.fillStyle="#10392f";ctx.beginPath();ctx.arc(x(j),y(lines[1][j*samplesPerStep]),4,0,2*Math.PI);ctx.fill();
  }
}

function describeBrakes(m) {
  const immediate=m.brakeReference==="immediate";
  const sameDelay=m.brakeReference==="step";
  const name = (shape,pct,quarters) => quarters ? [quarters[0],pct,quarters[1]].join(" / ")+"%" :
    shape==="custom" ? pct+"% at halfway" : profileNames[shape];
  const base=m.smoothRise ? "Straight-line rise" : name(m.brakeReference,m.referenceMidpointPct,m.quarters?.reference) ??
    (sameDelay ? "Full strength after delay" : immediate ? "Immediate brake" : "Without brake");
  let trial="With brake";
  if (m.smoothRise) trial="Smooth rise";
  else if (m.matchedProfiles || m.profile!=="linear") trial=name(m.profile,m.midpointPct,m.quarters?.selected);
  else if (m.riseMs || sameDelay) trial=m.riseMs+" ms rise";
  else if (m.delayMs || immediate) trial=m.delayMs+" ms delay";
  el("base-title").textContent=el("base-column").textContent=base;
  el("trial-title").textContent=el("trial-column").textContent=trial;
  el("base-peak-label").textContent=sameDelay ? "Peak with 0 ms rise" : immediate ? "Peak with immediate brake" : "Peak without brake";
  el("trial-peak-label").textContent=m.riseMs || sameDelay ? "Peak with "+m.riseMs+" ms rise" :
    m.delayMs || immediate ? "Peak at "+m.delayMs+" ms delay" : "Peak with brake";
  el("change-label").textContent=sameDelay ? "Peak change due to rise time" : immediate ? "Change from immediate brake" : "Change from no brake";
  if (m.matchedProfiles) {
    el("base-peak-label").textContent="Reference · "+base.toLowerCase();
    el("trial-peak-label").textContent="Selected · "+trial.toLowerCase();
    el("change-label").textContent="Peak change from reference";
  }
  const digits=m.smoothRise ? 4 : 2;
  el("unbraked-peak").textContent=deg(m.referenceExcursion,digits);
  el("braked-peak").textContent=deg(m.excursion,digits);
  const change=m.excursion-m.referenceExcursion;
  const resolution=10**(-digits);
  el("brake-change").textContent=m.quarters && change!==0 && Math.abs(change*radiansToDegrees)<resolution ?
    "<"+resolution+"° "+(change<0 ? "less" : "more") : signedDeg(change,digits);
  const key="solid green = "+trial.toLowerCase()+", dashed gray = "+base.toLowerCase();
  el("capacity-figure").hidden=!m.matchedProfiles;
  if (m.matchedProfiles) {
    let caption="Available brake capacity (N·m) · "+key+".";
    if (m.smoothRise && m.riseMs>0 && m.brakeNm>0) {
      const anchors=[m.quarters.selected[0],m.midpointPct,m.quarters.selected[1]].map(pct=>torqueLimit(m.brakeNm*pct/100));
      caption+=" At 25%, 50% and 75% of the rise, both curves are set to "+anchors.join(", ")+
        ", respectively. Markers appear within the 500 ms observation.";
    } else if (m.quarters && m.riseMs>0 && m.brakeNm>0) {
      caption+=" Markers show 25%, 50% and 75% of the rise when they fall within the 500 ms observation. Both brakes are set to "+
        torqueLimit(m.brakeNm*m.midpointPct/100)+" at halfway.";
    } else if (m.riseMs>0 && m.brakeNm>0) {
      const halfwayMs=m.delayMs+m.riseMs/2;
      if (halfwayMs<=500) caption+=" At halfway (+"+halfwayMs+" ms after loss), the markers show "+
        torqueLimit(m.brakeNm*m.midpointPct/100)+" selected and "+torqueLimit(m.brakeNm*m.referenceMidpointPct/100)+" reference.";
      else caption+=" The rise midpoint falls beyond the 500 ms observation.";
    }
    el("capacity-caption").textContent=caption;
  }
  el("angle-caption").textContent="Left foot relative to shin · "+key;
  const waiting=m.brakeNm>0 && m.delayMs>0;
  el("history-caption").textContent="Rotation from the shared loss pose · "+key+
    (waiting ? ". Tan marks the "+m.delayMs+" ms delay." : ".")+
    (m.brakeNm && m.riseMs && m.delayMs<500 ? " Blue marks the rise in braking capacity." : "");
  el("peak-detail").textContent="Each peak is the farthest the ankle rotated from its angle at signal loss.";
  if (m.smoothRise) el("peak-detail").textContent+=" The largest angle difference at the same instant was "+
    deg(m.separation,digits)+".";
  let detail="The brake is off in both runs.";
  if (m.brakeNm>0) {
    detail="At "+seconds(m.lossCycle+m.delayMs/10)+", the selected brake engages"+
      (m.delayMs===500 ? " at the end of observation" : "")+". At that instant the ankle has rotated "+
      deg(m.angleAtEngagement-m.angleAtLoss)+" from the loss pose.";
    if (m.riseMs>0) {
      const fullMs=m.delayMs+m.riseMs;
      if (fullMs<=500) detail+=" Full strength is reached at "+seconds(m.lossCycle+fullMs/10)+".";
      else detail+=" At the end of observation, capacity is "+torqueLimit(result.trial.at(-1).brakeNm)+" of "+torqueLimit(m.brakeNm)+".";
      if (!sameDelay && !m.matchedProfiles) detail+=" With the same delay and a 0 ms rise, peak rotation is "+deg(m.timingExcursion)+
        ". Gradual engagement changes the peak by "+signedDeg(m.excursion-m.timingExcursion)+".";
    } else if (m.matchedProfiles) detail+=" With zero rise time, both profiles reach full strength at once.";
    else if (!immediate && !sameDelay && m.delayMs>0) detail+=" Immediate braking peaks at "+deg(m.timingExcursion)+
      ". The delay changes peak rotation by "+signedDeg(m.excursion-m.timingExcursion)+".";
  }
  el("delay-detail").textContent=detail;
}

function renderYield(at, frame, m) {
  const after=at>=m.lossCycle;
  const digits=m.smoothRise ? 4 : 2;
  el("trial-delta").textContent=after ? deg(frame.angles[0]-m.angleAtLoss,digits)+" from loss pose" : "Left sensor reporting";
  el("base-delta").textContent=after ? deg(result.baseline[at].angles[0]-m.angleAtLoss,digits)+" from loss pose" : "Left sensor reporting";
  if (m.riseMs>0 && after) {
    el("trial-delta").textContent+=" · brake "+torqueLimit(frame.brakeNm);
    el("base-delta").textContent+=" · brake "+torqueLimit(result.baseline[at].brakeNm);
  }
  el("load-detail").textContent="At signal loss, the left foot carried "+m.footLoadN.toFixed(1)+
    " N vertically. Model weight "+m.weightN.toFixed(1)+" N · additional torso load "+m.loadN+" N.";
  if (!compareBrake) {
    el("delta-angle").textContent=after ? deg(frame.angles[0]-m.angleAtLoss) : "Before loss";
    el("peak-travel").textContent=deg(m.excursion);
    el("peak-gap").textContent=deg(m.separation);
    el("peak-detail").textContent="The largest rotation from the loss pose occurred "+Math.round(m.peakTime*1000)+" ms after signal loss.";
  }
  const {ctx,w,h}=canvasInPixels(el("angle-detail"));
  const x=w*.36, y=h*.7, length=Math.min(w*.48,100);
  ctx.lineCap="round";ctx.strokeStyle="#627977";ctx.lineWidth=7;
  ctx.beginPath();ctx.moveTo(x,y-48);ctx.lineTo(x,y);ctx.stroke();
  function foot(angle, color, dash, width) {
    ctx.setLineDash(dash);ctx.lineWidth=width;ctx.strokeStyle=color;
    ctx.beginPath();ctx.moveTo(x-12*Math.cos(angle),y+12*Math.sin(angle));
    ctx.lineTo(x+length*Math.cos(angle),y-length*Math.sin(angle));ctx.stroke();
  }
  foot(frame.angles[0],"#13785f",[],7);
  if (compareBrake) foot(result.baseline[at].angles[0],"#465855",[4,4],2);
  else if (after) foot(m.angleAtLoss,"#65706f",[4,4],2);
  ctx.setLineDash([]);ctx.beginPath();ctx.arc(x,y,4.5,0,Math.PI*2);ctx.fillStyle="#183c36";ctx.fill();
  drawHistory(result.baseline,result.trial,m,at);
  if (m.matchedProfiles) drawHistory(result.baseline,result.trial,m,at,true);
}

function render() {
  if (!result) return;
  const at = Math.round(position), a = result.baseline[at], b = result.trial[at];
  draw(el("base-view"),a); draw(el("trial-view"),b);
  el("timeline").value=at; el("clock").textContent=seconds(at);
  el("timeline").setAttribute("aria-valuetext",seconds(at));
  rows.forEach(({format,cells}) => {cells[0].textContent=format(a);cells[1].textContent=format(b);});
  for (const [i,frame] of [a,b].entries()) {
    footMeters[i].forEach(({meter,value},side) => {
      meter.value=frame.force[side];value.textContent=frame.force[side].toFixed(1)+" N";
    });
  }
  const lost = sides.filter((_,i) => b.status[i] === 5);
  let detail = lost.length === 2 ? "Both ankle controllers interrupted." :
    lost.length ? lost[0]+" controller interrupted. "+(lost[0]==="Left"?"Right":"Left")+" controller active." :
    "Both ankle controllers active.";
  if (result.measurement) {
    renderYield(at,b,result.measurement);
    detail=b.silent ? "Left sensor silent. Both ankle drives off. Showing passive motion." : "Left sensor reporting. Both ankle drives active.";
    if (compareBrake && b.silent) {
      const m=result.measurement;
      const remaining=m.delayMs-(at-m.lossCycle)*10;
      let brakeStatus="Brake set to zero in both runs.";
      if (m.brakeNm>0) brakeStatus=remaining>0 ? "Selected brake waiting until "+seconds(m.lossCycle+m.delayMs/10)+"." :
        b.brakeNm<m.brakeNm ? "Selected brake building strength." : "Selected brake engaged ("+m.brakeNm+" N·m limit).";
      detail="Sensor lost in both runs. All ankle drives off. "+brakeStatus;
    }
  }
  const status = (at === result.trial.length-1 ? "Observation ended. " : "") + detail;
  if (!pending && el("status").textContent !== status) el("status").textContent=status;
}

function setPlaying(on) {
  cancelAnimationFrame(request);
  playing=on;lastTime=undefined;
  el("play").textContent=on ? "Pause" : result && position >= result.trial.length-1 ? "Replay transfer" : "Play transfer";
  if (on) request=requestAnimationFrame(tick);
}
function tick(now) {
  if (!playing || pending || !result) return;
  // One simulated second takes four display seconds so an interruption is visible.
  if (lastTime !== undefined) position=Math.min(result.trial.length-1, position+Math.min(100,now-lastTime)/40);
  lastTime=now;render();
  if (position >= result.trial.length-1) setPlaying(false);
  else request=requestAnimationFrame(tick);
}
function fail() {
  pending=false;setPlaying(false);
  el("settings").disabled=true;el("timeline").disabled=true;el("play").disabled=true;
  el("status").textContent="The browser could not calculate this transfer. Reload to retry or open Recorded QNX runs.";
}
function showQuarterComparison() {
  const smooth=el("quarter-comparison").value==="smooth";
  const heading=smooth ? "Smooth vs. straight-line rise" : "Quarter-rise comparison";
  document.title=heading+" · ReGain Research Studio";
  el("heading").textContent=heading;
  el("question").textContent=smooth ? "How far does the ankle rotate when both brakes reach the same strengths but take different paths between them?" :
    "With halfway strength held fixed, how much does changing the brake earlier or later affect ankle rotation?";
  el("quarter-settings").classList.toggle("shared-curve",smooth);
  for (const point of ["25","75"]) {
    el("ref"+point).parentElement.hidden=smooth;
    el("q"+point+"-arm").textContent=smooth ? "Both brakes" : "Selected";
  }
  const shape=smooth ? "The straight-line brake connects the shared strengths with straight segments. The smooth brake passes through each strength with a continuous slope and eases into engagement and full strength." :
    "Available brake torque changes linearly between your settings at 25%, 50% and 75% of the rise, from zero at engagement to the same final limit.";
  el("assumption").textContent="Both runs cut motor torque at sensor loss and use the same load, support and prescribed hip and knee motion. "+shape+" The ankle can still move under load.";
}
function setQuarterBounds() {
  const mid=el("shared-mid").value;
  for (const id of ["q25","ref25"]) el(id).max=mid;
  for (const id of ["q75","ref75"]) el(id).min=mid;
}
function updateQuarterControls(brakeNm,riseMs) {
  setQuarterBounds();
  for (const id of ["shared-mid","q25","q75","ref25","ref75"]) {
    const slider=el(id);
    const value=riseMs===0 ? "Instant rise" : brakeNm===0 ? "Brake off" :
      slider.value+"% · "+torqueLimit(brakeNm*Number(slider.value)/100);
    el(id+"-value").textContent=value;
    slider.setAttribute("aria-valuetext",value);
    slider.disabled=!riseMs || !brakeNm || slider.min===slider.max;
  }
}
function updateMidpointControls(brakeNm,riseMs) {
  const matched = el("brake-reference").value==="custom" || Object.hasOwn(presetMidpoints,el("brake-reference").value);
  for (const [select,input,output,group] of [
    ["brake-profile","brake-midpoint","midpoint-value","midpoint-settings"],
    ["brake-reference","reference-midpoint","reference-midpoint-value","reference-midpoint-settings"]
  ]) {
    const shape=el(select).value, slider=el(input);
    el(group).hidden=!matched && shape!=="custom";
    if (Object.hasOwn(presetMidpoints,shape)) slider.value=presetMidpoints[shape];
    slider.disabled=riseMs===0 || brakeNm===0;
    const value=slider.value+"% · "+torqueLimit(brakeNm*Number(slider.value)/100);
    el(output).textContent=riseMs===0 ? "Instant rise" : brakeNm===0 ? "Brake off" : value;
    slider.setAttribute("aria-valuetext",el(output).textContent);
  }
}
function solve(focus = true) {
  const fault = el("fault").value, step=Number(el("when").value);
  el("when-value").textContent=seconds(step);
  el("when").setAttribute("aria-valuetext", seconds(step));
  el("when").disabled = el("interrupt").disabled = !sensorLoss && fault === "none";
  focusAfterChange=focus;
  el("status").textContent="Calculating the two transfers…";
  el("timeline").disabled=el("play").disabled=true;
  const task={id:++wanted, direction:el("direction").value,
    stops:sides.map(side => fault === "both" || fault === side.toLowerCase() ? step+1 : null)};
  if (sensorLoss) task.device={lossCycle:step,loadN:Number(el("torso-load").value)};
  if (compareBrake) {
    const delayMs=Number(el("brake-delay").value);
    const riseMs=Number(el("brake-rise").value);
    el("delay-value").textContent=delayMs+" ms";
    el("rise-value").textContent=riseMs+" ms";
    el("brake-delay").setAttribute("aria-valuetext",delayMs+" milliseconds");
    el("brake-rise").setAttribute("aria-valuetext",riseMs+" milliseconds");
    const brakeNm=Number(el("brake-limit").value);
    Object.assign(task.device,{brakeNm,delayMs,riseMs});
    if (quarterMode) {
      updateQuarterControls(brakeNm,riseMs);
      const pct=id => Number(el(id).value), mid=pct("shared-mid");
      const smoothRise=el("quarter-comparison").value==="smooth", selected=[pct("q25"),pct("q75")];
      Object.assign(task.device,{profile:"custom",brakeReference:"custom",midpointPct:mid,referenceMidpointPct:mid,smoothRise,
        quarters:{selected,reference:smoothRise ? selected : [pct("ref25"),pct("ref75")]}});
    } else {
      updateMidpointControls(brakeNm,riseMs);
      Object.assign(task.device,{midpointPct:Number(el("brake-midpoint").value),referenceMidpointPct:Number(el("reference-midpoint").value),
        profile:el("brake-profile").value,brakeReference:el("brake-reference").value});
    }
  }
  if (pending) queued=task;
  else {pending=true;session.postMessage(task);}
}
function receive({data}) {
  if (queued) {session.postMessage(queued);queued=null;return;}
  if (data.id !== wanted) return;
  if (data.error) {console.error(data.error);fail();return;}
  const first=!result;
  result=data;pending=false;
  if (compareBrake) describeBrakes(data.measurement);
  el("settings").disabled=el("timeline").disabled=el("play").disabled=false;
  el("timeline").max=result.trial.length-1;
  if (first) position = reduced.matches ? Number(el("when").value)+25 : 0;
  else if (focusAfterChange) position = Math.min(result.trial.length-1, Number(el("when").value)+(playing ? 0 : 20));
  else position=Math.min(position,result.trial.length-1);
  render();
  setPlaying(first ? !reduced.matches : playing);
}
el("play").onclick=() => {
  if (!playing && position >= result.trial.length-1) position=0;
  setPlaying(!playing);render();
};
el("timeline").oninput=() => {position=Number(el("timeline").value);setPlaying(false);render();};
el("interrupt").onclick=() => {
  el("when").value=Math.max(Number(el("when").min),Math.min(Number(el("when").max),Math.round(position)));
  solve();
};
for (const id of ["direction","fault","torso-load","brake-limit","brake-reference"]) el(id).onchange=() => solve();
el("brake-profile").onchange=() => {
  const reference=el("brake-reference");
  if (el("brake-profile").value==="custom" && reference.value!=="custom" && !Object.hasOwn(presetMidpoints,reference.value))
    reference.value="linear";
  solve();
};
let editFrame;
el("quarter-settings").oninput=event => {
  if (event.target.id==="quarter-comparison") {
    showQuarterComparison();
    const url=new URL(location.href);
    for (const [key,input] of [["shape","quarter-comparison"],["mid","shared-mid"],["q25","q25"],["q75","q75"],
      ["ref25","ref25"],["ref75","ref75"],["delay","brake-delay"],["rise","brake-rise"]]) url.searchParams.set(key,el(input).value);
    history.replaceState(null,"",url);
  }
  updateQuarterControls(Number(el("brake-limit").value),Number(el("brake-rise").value));
  cancelAnimationFrame(editFrame);
  editFrame=requestAnimationFrame(() => solve(false));
};
for (const [input,select] of [["brake-midpoint","brake-profile"],["reference-midpoint","brake-reference"]]) {
  el(input).oninput=() => {
    el(select).value="custom";
    updateMidpointControls(Number(el("brake-limit").value),Number(el("brake-rise").value));
    cancelAnimationFrame(editFrame);
    editFrame=requestAnimationFrame(() => solve());
  };
}
for (const id of ["when","brake-delay","brake-rise"]) el(id).oninput=() => {
  if (id==="when") el("when-value").textContent=seconds(Number(el(id).value));
  else el(id==="brake-rise" ? "rise-value" : "delay-value").textContent=el(id).value+" ms";
  cancelAnimationFrame(editFrame);
  editFrame=requestAnimationFrame(() => solve());
};
document.addEventListener("visibilitychange",() => {if (document.hidden) setPlaying(false);});
reduced.addEventListener("change",() => {if (reduced.matches) setPlaying(false);});
new ResizeObserver(render).observe(el("base-view"));
try {
  session=new Worker("./worker.js",{type:"module"});
  session.onmessage=receive;session.onerror=fail;solve(false);
} catch { fail(); }
