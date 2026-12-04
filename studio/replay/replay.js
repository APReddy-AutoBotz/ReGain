"use strict";
const records = JSON.parse(document.getElementById("replay-data").textContent);
const byId = id => document.getElementById(id);
const svgNS = "http://www.w3.org/2000/svg";
const colors = ["#272d31", "#626a70", "#464e53", "#343a3f", "#687076"];
const dashes = ["none", "8 3", "2 3", "9 3 2 3", "12 4 3 4 3 4"];
const measures = [
  ["left_normal_n", "Left foot normal force", "N"], ["right_normal_n", "Right foot normal force", "N"],
  ["left_command", "Left ankle command", "normalized"], ["right_command", "Right ankle command", "normalized"],
  ["left_status", "Left supervisor status", ""], ["right_status", "Right supervisor status", ""],
  ["support_x_n", "Horizontal support force", "N"]
];
const pretty = (n, digits) => n.toFixed(digits);
const signed = (n, digits) => (n > 0 ? "+" : "") + pretty(n, digits);
function svg(tag, attrs = {}, label) {
  const el = document.createElementNS(svgNS, tag);
  for (const [key, val] of Object.entries(attrs)) el.setAttribute(key, val);
  if (label !== undefined) el.textContent = label;
  return el;
}
function item(tag, content) {
  const el = document.createElement(tag);
  el.textContent = content;
  return el;
}
const presets = byId("preset"), slider = byId("cycle");
const valueCells=measures.map(([,label,unit])=>{
  const tr=document.createElement("tr"), th=item("th",label+(unit ? " ("+unit+")" : ""));
  th.scope="row";
  const cells=[item("td",""),item("td","")];
  tr.append(th,...cells); byId("values").append(tr);
  return cells;
});
const planarCards=[];
const headline = new URLSearchParams(location.search).get("view") === "headline";
document.body.classList.toggle("headline", headline);
document.body.classList.toggle("capture-clip", new URLSearchParams(location.search).get("view") === "capture");
document.body.classList.toggle("capture-charts", new URLSearchParams(location.search).get("view") === "charts");
const lab = ReGainLab.mount(byId("recorded-lab"),byId("replay-planar"));
function showRecordedClip() {
  if (byId("recorded-lab").dataset.mode !== "planar") return;
  const figure = byId("recorded-clip"), video = figure.querySelector("video");
  if (!video.dataset.src) return;
  byId("clip-run").textContent = records.presets.find(p=>p.id==="kill-left").label;
  video.poster = video.dataset.poster;
  video.src = video.dataset.src;
  figure.hidden = false;
}
showRecordedClip();
byId("recorded-lab").addEventListener("planarview", showRecordedClip);
let playback = null, animation = 0;
function pause() {
  cancelAnimationFrame(animation);
  playback = null;
  byId("play").textContent = "Play transfer";
  lab.setPlaying(false);
}
function tick(now) {
  if (!playback) return;
  const elapsed = playback.startTime + (now-playback.wallTime)*.001*playback.rate;
  let index = Number(slider.value);
  while (index+1 < cycles.length && positions.get(cycles[index+1]) <= elapsed) index++;
  if (Number(slider.value)!==index) { slider.value=index; inspect(); }
  if (index===cycles.length-1) pause();
  else animation=requestAnimationFrame(tick);
}
function play() {
  if (Number(slider.value)===cycles.length-1) {slider.value=0;inspect();}
  playback={startTime:positions.get(cycles[Number(slider.value)]),wallTime:performance.now(),rate:Number(byId("speed").value)};
  byId("play").textContent="Pause transfer";
  lab.setPlaying(true);
  cancelAnimationFrame(animation);
  animation=requestAnimationFrame(tick);
}
byId("play").addEventListener("click",()=>playback?pause():play());
byId("speed").addEventListener("change",()=>{if(playback) play();});
document.addEventListener("visibilitychange",()=>{if(document.hidden) pause();});
for (const p of records.presets) presets.add(new Option(p.label, p.id));
let pair, runs, cycles, samples, positions, selected, cursorLines = [];
function series(keys) {
  return runs.flatMap((run, i) => keys.map(([key, name]) => ({
    label: run.label + " · " + name, values: run.cycles.map(c => [c.time_s, c[key]]), index: i
  })));
}
function panel(title) {
  const section = document.createElement("section");
  section.className = "plot";
  section.append(item("h3", title));
  const graph = svg("svg", {role:"img", "aria-label":title + ". See the selected cycle table for values."});
  section.append(graph);
  byId("charts").append(section);
  return [section, graph];
}
function legend(section, lines) {
  const box = document.createElement("div");
  box.className = "legend";
  lines.forEach((line, i) => {
    const key = document.createElement("span"), icon = svg("svg", {viewBox:"0 0 36 8", "aria-hidden":"true"});
    icon.append(svg("line", {x1:0,x2:36,y1:4,y2:4,stroke:colors[i],"stroke-width":2.3,"stroke-dasharray":dashes[i]}));
    key.append(icon, document.createTextNode(line.label));
    box.append(key);
  });
  section.append(box);
}
function plot(title, lines, axes) {
  const [section, graph] = panel(title);
  const {width,x,left,right} = axes, top = 10, bottom = 92;
  graph.setAttribute("viewBox", "0 0 " + width + " 115");
  const ys = lines.flatMap(line => line.values.map(point => point[1]).filter(Number.isFinite));
  const lo = Math.min(0, ...ys), hi = Math.max(0, ...ys);
  const y = n => bottom - (n-lo) / (hi-lo || 1) * (bottom-top);
  for (const tick of new Set([lo, hi, ...(lo < 0 && hi > 0 ? [0] : [])])) {
    graph.append(svg("line", {x1:left,x2:right,y1:y(tick),y2:y(tick),stroke:"#c9d5d6"}));
    graph.append(svg("text", {x:left-5,y:y(tick)+4,"text-anchor":"end","font-size":11}, Number(tick.toPrecision(3))));
  }
  lines.forEach((line,i) => {
    let d = "", move = true;
    for (const [t,v] of line.values) {
      if (!Number.isFinite(v)) { move = true; continue; }
      d += (move ? "M" : "L") + x(t).toFixed(2) + " " + y(v).toFixed(2);
      move = false;
    }
    graph.append(svg("path", {d,fill:"none",stroke:colors[i],"stroke-width":1.8,"stroke-dasharray":dashes[i]}));
  });
  marks(graph, axes, top, bottom);
  legend(section, lines);
}
function marks(graph, {x,left,right}, top, bottom) {
  const stamp = seq => positions.get(seq);
  if (pair.fault_cycle != null) {
    const fx = x(stamp(pair.fault_cycle));
    graph.append(svg("line", {x1:fx,x2:fx,y1:top,y2:bottom,stroke:"#30363a","stroke-width":2,"stroke-dasharray":"3 2"}));
  }
  const cursor = svg("line", {y1:top,y2:bottom,stroke:"#172e32","stroke-width":1.5});
  graph.append(cursor);
  cursorLines.push([cursor,x]);
  for (const [pos, seq, anchor] of [[left,cycles[0],"start"],[right,cycles.at(-1),"end"]]) {
    graph.append(svg("text",{x:pos,y:bottom+17,"font-size":11,"text-anchor":anchor},pretty(stamp(seq),2)+" s"));
  }
}
function statusBands(axes) {
  const [,graph] = panel("Supervisor status by ankle");
  const {width,x} = axes;
  graph.setAttribute("viewBox","0 0 "+width+" 146");
  const background = {APPROVED:"#e1e4e6",DEGRADED_APPROVED:"#db920d",STOP:"#c42d36"};
  let row = 0;
  for (const [i,run] of runs.entries()) {
    for (const leg of ["left","right"]) {
      const y = row++ * 30 + 6;
      graph.append(svg("text",{x:0,y:y+9,"font-size":10},(i === 0 ? "A " : "B ")+leg));
      let start = 0;
      while (start < run.cycles.length) {
        const field = leg+"_status", first = run.cycles[start], state = first[field];
        let end = start+1;
        while (end < run.cycles.length && run.cycles[end][field] === state) end++;
        const x1=x(first.time_s), x2=x(run.cycles[Math.min(end,run.cycles.length-1)].time_s);
        const rect=svg("rect",{x:x1,y,width:Math.max(1,x2-x1),height:17,fill:background[state]||"#eee",stroke:"#455957","stroke-width":.6});
        rect.append(svg("title",{},run.label+" · "+leg+" · "+state+" · cycles "+first.seq+"–"+run.cycles[end-1].seq));
        graph.append(rect);
        const label = x2-x1 > state.length * 6.5 ? state : state.charAt(0);
        if (x2-x1 > 10) graph.append(svg("text",{x:x1+2,y:y+12,"font-size":10,fill:state==="STOP" ? "#fff" : "#1c2226"},label));
        start=end;
      }
    }
  }
  marks(graph, axes, 3, 121);
  byId("charts").lastChild.append(item("small","A = "+runs[0].label+" · B = "+runs[1].label+". Full status names appear in the cycle table."));
}
function draw() {
  const charts = byId("charts");
  charts.replaceChildren(); cursorLines=[];
  const column = parseFloat(getComputedStyle(charts).gridTemplateColumns);
  const width = Math.max(260, Math.round(column || charts.getBoundingClientRect().width));
  const left=46,right=width-6,t0=positions.get(cycles[0]),span=positions.get(cycles.at(-1))-t0 || 1;
  const axes={width,left,right,x:t=>left+(t-t0)/span*(right-left)};
  const normals=series([["left_normal_n","left"],["right_normal_n","right"]]);
  normals.push({label:"Synthetic envelope",values:[[t0,runs[0].envelope_n],[t0+span,runs[0].envelope_n]]});
  plot("Normal force under each foot (N)",normals,axes);
  plot("Applied ankle commands (normalized)",series([["left_command","left"],["right_command","right"]]),axes);
  statusBands(axes);
  plot("Horizontal support force (N)",series([["support_x_n","support"]]),axes);
  inspect();
}
function inspect() {
  selected=cycles[Number(slider.value)];
  const t=positions.get(selected);
  const sample=samples[1].get(selected);
  lab.update(sample && {
    pose:sample.pose, contacts:sample.contacts, support:sample.support_x_n, two:true, model:records.model, source:"Recorded native QNX 8.0 run",
    states:{left:sample.left_status, right:sample.right_status}, seq:selected, first:cycles[0],
    last:cycles.at(-1), fault:pair.fault_cycle, session:pair.comparison, initialPose:runs[1].cycles[0].pose
  });
  byId("position").textContent=selected+" · "+pretty(t,3)+" s";
  slider.setAttribute("aria-valuetext","Cycle "+selected+", "+pretty(t,3)+" seconds");
  if(!playback || !byId("replay-planar").hidden) for (const [index,run] of runs.entries()) {
    const sample=samples[index].get(selected);
    const card=item("section","");
    card.append(item("strong",run.label));
    if (sample) {
      const image=svg("svg",{viewBox:"0 0 230 86",role:"img","aria-label":"Recorded ankle angles for "+run.label});
      ["left","right"].forEach((side,i) => {
        const x=32+109*i, deg=sample[side+"_angle_rad"]*180/Math.PI;
        image.append(svg("path",{d:"M"+x+" 9 v34",stroke:"#526668","stroke-width":7}));
        image.append(svg("path",{d:"M"+(x-12)+" 43 h54",stroke:"#526668","stroke-dasharray":"3 2"}));
        image.append(svg("path",{d:"M"+(x-10)+" 43 h47",transform:"rotate("+(-deg)+" "+x+" 43)",
          stroke:"#3f484e","stroke-width":7,"stroke-linecap":"round"}));
        image.append(svg("text",{x:x-18,y:77,"font-size":13},side+" "+pretty(deg,2)+"°"));
      });
      card.append(image);
    } else card.append(item("p","No observation at this cycle."));
    if (planarCards[index]) planarCards[index].replaceWith(card);
    else byId("ankle-poses").append(card);
    planarCards[index]=card;
  }
  for (const [line,x] of cursorLines) {
    line.setAttribute("x1",x(t)); line.setAttribute("x2",x(t));
  }
  measures.forEach(([key],m)=>{
    for (const [index,run] of samples.entries()) {
      const value=run.get(selected)?.[key];
      const td=valueCells[m][index], content=value == null ? "—" : typeof value==="number" ? pretty(value,4) : value;
      if(td.textContent!==content) td.textContent=content;
      td.title=value == null ? "" : String(value);
    }
  });
}
function selectPreset() {
  pause();
  pair=records.presets.find(p=>p.id===presets.value);
  runs=[records.runs[pair.baseline],records.runs[pair.comparison]];
  samples=runs.map(run=>new Map(run.cycles.map(c=>[c.seq,c])));
  positions=new Map(runs.flatMap(run=>run.cycles.map(c=>[c.seq,c.time_s])));
  cycles=[...positions.keys()].sort((a,b)=>a-b);
  const trade=pair.id==="tradeoff", [a,b]=runs.map(r=>r.metrics.right_peak_resultant_n);
  byId("title").textContent=pair.label;
  const incomplete=runs.some(run=>!run.completed);
  const peakText=value=>value == null ? "No observations" : pretty(value,1)+" N";
  byId("metric").textContent=incomplete ? "Right foot · peak over each observed part of the scoring window" : "Right foot · peak resultant force in the scoring window";
  byId("peaks").textContent=peakText(a)+" → "+peakText(b);
  let difference="See the observed intervals below.";
  if (!incomplete && a != null && b != null) {
    difference=pair.id==="kill-left"
      ? signed(b-a,1)+" N under the right foot, about "+pretty(100*(b-a)/runs[0].weight_n,1)+"% of body weight."
      : signed(b-a,1)+" N versus "+runs[0].label;
  }
  byId("difference").textContent=difference;
  const [s0,s1]=runs.map(r=>r.metrics.rms_support_x_n);
  byId("explanation").textContent=trade
    ? "The coordinated controller lowered the initially loaded foot’s peak force. RMS horizontal support rose from "+pretty(s0,3)+" N to "+pretty(s1,3)+" N. This pair failed the combined criterion."
    : "QNX detected the lost policy process"+(pair.id==="kill-both" ? "es and supervised the ramp toward zero on both virtual ankles." : " and supervised a ramp toward zero on that virtual ankle. The other ankle continued to receive fresh policy approvals.");
  byId("pair").textContent=pair.matched ? "Matched start · identical initial integration-state digest." : "Different initial states · interpret this comparison as unpaired.";
  byId("coverage").textContent=runs.filter(run=>!run.completed).map(run=>run.label+" ended early ("+run.termination+"). Only the observed steps are shown: "+(run.observed_window_steps?.join("–") || "none within the scoring window")+".").join(" ");
  byId("baseline").textContent=runs[0].label; byId("comparison").textContent=runs[1].label;
  byId("event").textContent=pair.fault_cycle == null ? "Controller comparison throughout the transfer." : "Dotted marker · "+pair.fault_label+" at cycle "+pair.fault_cycle+".";
  byId("reconstruction").textContent=runs.some(r=>r.support_reconstructed) ? "The fault recording retained ankle decisions and foot loads. Its support trace was reconstructed by replaying those native commands against the retained initial state and checking the recorded observations, outcome metrics and final state." : "Both support traces come from the recorded matched study.";
  const sourceList=pair.sources.map(path=>{
    const li=document.createElement("li"), a=item("a",path), source=records.sources[path];
    a.href=source.url;li.append(a,item("code","SHA-256 "+source.sha256));return li;
  });
  byId("sources").replaceChildren(...sourceList);
  slider.min=0; slider.max=cycles.length-1;
  slider.value=Math.max(0,cycles.indexOf(pair.fault_cycle));
  draw();
}
slider.addEventListener("input",()=>{pause();inspect();});
byId("recorded-lab").addEventListener("planarview",inspect);
presets.addEventListener("change",selectPreset);
if (location.pathname==="/replay") byId("back").hidden=false;
if (location.pathname.endsWith("/compare.html") && location.protocol!=="file:") {
  byId("motion-link").href="./transfer.html"; byId("motion-link").hidden=false;
}
selectPreset();
window.addEventListener("resize",draw);
window.addEventListener("beforeprint",draw);
window.addEventListener("afterprint",draw);
