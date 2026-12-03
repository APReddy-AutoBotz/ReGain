const el = id => document.getElementById(id);
const palette = ["#71e1c0","#f8bb79"];
const sides = ["Left","Right"];
const radiansToDegrees = 180 / Math.PI;
const seconds = cycle => (cycle / 100).toFixed(2) + " s";
const reduced = matchMedia("(prefers-reduced-motion: reduce)");
const experiment = new URLSearchParams(location.search).get("experiment");
const compareBrake = experiment === "ankle-brake";
const sensorLoss = compareBrake || experiment === "sensor-loss";
const activeLink = compareBrake ? "brake-link" : sensorLoss ? "loss-link" : "control-link";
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
  el("question").textContent="Under the same load, how far does the left ankle rotate after sensor loss with and without a brake?";
  el("base-title").textContent=el("base-column").textContent="Without brake";
  el("trial-title").textContent=el("trial-column").textContent="With brake";
  el("brake-settings").hidden=false;
  el("sensor-stats").hidden=true;
  el("brake-stats").hidden=false;
  el("loss-title").textContent="Peak ankle rotation in the first 0.50 s";
  el("angle-caption").textContent="Left foot relative to shin · solid with brake, dashed without";
  el("history-caption").textContent="Rotation from the shared loss pose · solid green with brake, dashed gray without";
  el("assumption").textContent="Both runs lose the left encoder reading and switch off both ankle motors. The left brake engages immediately in the braked run and resists rotation up to the selected torque limit. It can slip. Gravity, joint damping, support and prescribed hip and knee motion continue in both runs. Brake strength and engagement time are simulation assumptions.";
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
  ...sides.map((s,i) => [s+" ankle angle", f => (f.angles[i]*radiansToDegrees).toFixed(2)+"°"]),
  ...sides.map((s,i) => [s+" foot resultant force", f => f.force[i].toFixed(1)+" N"]),
  ...sides.map((s,i) => [s+" ankle command", f => f.commands[i] === null ? "Drive off" : f.commands[i].toFixed(3)]),
  ["Horizontal support force", f => f.support.toFixed(1)+" N"],
  ...(compareBrake ? [["Left brake torque limit", f => f.brakeNm+" N·m"]] : [])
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

function drawHistory(reference, trial, m, at) {
  const {ctx,w,h}=canvasInPixels(el("angle-history"));
  const lines=[reference,trial].map(frames => [0,...frames.slice(m.lossCycle+1)
    .flatMap(f => f.leftSubsteps.map(angle => (angle-m.angleAtLoss)*radiansToDegrees))]);
  const low=Math.floor(Math.min(...lines[0],...lines[1],0));
  const high=Math.max(low+1,Math.ceil(Math.max(...lines[0],...lines[1],0)));
  const x=i => 35+i/200*(w-50), y=v => 9+(high-v)/(high-low)*(h-32);
  ctx.font="11px system-ui";ctx.fillStyle="#3b5450";
  for (const tick of new Set([low,0,high])) {
    ctx.fillText(tick+"°",2,y(tick)+4);
    ctx.strokeStyle="#dae2dd";ctx.beginPath();ctx.moveTo(x(0),y(tick));ctx.lineTo(x(200),y(tick));ctx.stroke();
  }
  ctx.fillText("Loss",x(0),h-4);ctx.fillText("+0.50 s",w-49,h-4);
  lines.forEach((points,i) => {
    ctx.strokeStyle=i ? "#13785f" : "#596b6a";ctx.lineWidth=2;ctx.setLineDash(i ? [] : [5,4]);
    ctx.beginPath();points.forEach((v,j) => {if (j) ctx.lineTo(x(j),y(v)); else ctx.moveTo(x(j),y(v));});
    ctx.stroke();
  });
  ctx.setLineDash([]);
  if (at>=m.lossCycle) {
    const j=(at-m.lossCycle)*4;
    ctx.fillStyle="#10392f";ctx.beginPath();ctx.arc(x(j),y(lines[1][j]),4,0,2*Math.PI);ctx.fill();
  }
}

function renderYield(at, frame, m) {
  const deg = value => (value*radiansToDegrees).toFixed(2)+"°";
  const after=at>=m.lossCycle;
  el("trial-delta").textContent=after ? deg(frame.angles[0]-m.angleAtLoss)+" from loss pose" : "Left sensor reporting";
  el("base-delta").textContent=after ? deg(result.baseline[at].angles[0]-m.angleAtLoss)+" from loss pose" : "Left sensor reporting";
  el("load-detail").textContent="At signal loss, the left foot carried "+m.footLoadN.toFixed(1)+
    " N vertically. Model weight "+m.weightN.toFixed(1)+" N · additional torso load "+m.loadN+" N.";
  if (compareBrake) {
    el("unbraked-peak").textContent=deg(m.referenceExcursion);
    el("braked-peak").textContent=deg(m.excursion);
    const change=m.excursion-m.referenceExcursion;
    el("brake-change").textContent=(change>0 ? "+" : "")+deg(change);
    el("peak-detail").textContent="Each peak is the farthest the ankle rotated from its angle at signal loss. Change is the braked peak minus the unbraked peak.";
  } else {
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
    if (compareBrake && b.silent) detail="Sensor lost in both runs. All ankle drives off. "+
      (b.brakeNm ? "Left brake engaged in the second run ("+b.brakeNm+" N·m limit)." : "Brake set to zero in both runs.");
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
  if (compareBrake) task.device.brakeNm=Number(el("brake-limit").value);
  if (pending) queued=task;
  else {pending=true;session.postMessage(task);}
}
function receive({data}) {
  if (queued) {session.postMessage(queued);queued=null;return;}
  if (data.id !== wanted) return;
  if (data.error) {console.error(data.error);fail();return;}
  const first=!result;
  result=data;pending=false;
  el("settings").disabled=el("timeline").disabled=el("play").disabled=false;
  el("timeline").max=result.trial.length-1;
  if (first) position = reduced.matches ? Number(el("when").value)+25 : 0;
  else if (focusAfterChange) position = Math.min(result.trial.length-1, Number(el("when").value)+(playing ? 0 : 20));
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
for (const id of ["direction","fault","torso-load","brake-limit"]) el(id).onchange=() => solve();
let editFrame;
el("when").oninput=() => {
  el("when-value").textContent=seconds(Number(el("when").value));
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
