const el = id => document.getElementById(id);
const palette = ["#71e1c0","#f8bb79"];
const sides = ["Left","Right"];
const radiansToDegrees = 180 / Math.PI;
const seconds = cycle => (cycle / 100).toFixed(2) + " s";
const reduced = matchMedia("(prefers-reduced-motion: reduce)");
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
    if (frame.status[side] === 5) {
      ctx.beginPath();ctx.setLineDash([3,3]);ctx.strokeStyle="#fff";ctx.lineWidth=2;
      ctx.arc(...ankle,scale*.08,0,2*Math.PI);ctx.stroke();ctx.setLineDash([]);
    }
  }
}

const rows = [
  ...sides.map((s,i) => [s+" ankle angle", f => (f.angles[i]*radiansToDegrees).toFixed(2)+"°"]),
  ...sides.map((s,i) => [s+" foot resultant force", f => f.force[i].toFixed(1)+" N"]),
  ...sides.map((s,i) => [s+" ankle command", f => f.commands[i].toFixed(3)]),
  ["Horizontal support force", f => f.support.toFixed(1)+" N"]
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
  const detail = lost.length === 2 ? "Both ankle controllers interrupted." :
    lost.length ? lost[0]+" controller interrupted. "+(lost[0]==="Left"?"Right":"Left")+" controller active." :
    "Both ankle controllers active.";
  const status = (at === result.trial.length-1 ? "Transfer ended. " : "") + detail;
  if (!pending && el("status").textContent !== status) el("status").textContent=status;
}

function setPlaying(on) {
  cancelAnimationFrame(request);
  playing=on;lastTime=undefined;
  el("play").textContent=on ? "Pause" : position >= 260 ? "Replay transfer" : "Play transfer";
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
  el("when").disabled = el("interrupt").disabled = fault === "none";
  focusAfterChange=focus;
  el("status").textContent="Calculating the two transfers…";
  el("timeline").disabled=el("play").disabled=true;
  const task={id:++wanted, direction:el("direction").value,
    stops:sides.map(side => fault === "both" || fault === side.toLowerCase() ? step+1 : null)};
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
  if (first) position = reduced.matches ? 65 : 0;
  else if (focusAfterChange) position = Math.min(260, Number(el("when").value)+(playing ? 0 : 20));
  render();
  setPlaying(first ? !reduced.matches : playing);
}
el("play").onclick=() => {
  if (!playing && position >= result.trial.length-1) position=0;
  setPlaying(!playing);render();
};
el("timeline").oninput=() => {position=Number(el("timeline").value);setPlaying(false);render();};
el("interrupt").onclick=() => {
  el("when").value=Math.min(259,Math.round(position));
  solve();
};
for (const id of ["direction","fault"]) el(id).onchange=() => solve();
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
