import {ReGainLab} from "./lab.js";
const $ = id => document.getElementById(id);
const fmt = (v, n = 1, suffix = "") => Number.isFinite(v) ? v.toFixed(n) + suffix : "—";
const active = s => s === "running" || s === "starting";
const names = { A: "A · Local active", B: "B · Mirroring", C: "C · Bilateral", "C-ablation": "C-ablation", phase: "Phase reference", passive: "Passive" };
const colors = { left: "#007e6e", right: "#ad691d", A: "#5274aa", B: "#b87821", C: "#008574" };
let live = { id: null, status: "idle", samples: [] }, last = [], preview = null, comparison = null;
let feedLost = false, targetOnline = false, busy = false, compareToken = 0, previewToken = 0, view = "", pollToken = 0;
function txt(id, value) { $(id).textContent = value; }
const oneArmOptions = Array.from($("arm").options, o => [o.value, o.textContent]);
const twoArmOptions = [["X2","X2 · Opposite-foot load"],["L2","L2 · Local impedance"],["X2-ablation","X2-ablation"],["Passive","Passive"]];
const twoMode = () => $("roles").value === "two-prosthesis";
const lab = ReGainLab.mount($("live-lab"), $("live-planar"));
function setArmChoices() {
    const options = twoMode() ? twoArmOptions : oneArmOptions;
    if ($("arm").options[0]?.value !== options[0][0])
        $("arm").replaceChildren(...options.map(([value, label]) => new Option(label, value)));
}
function notice(message) { txt("notice", message); $("notice").hidden = !message; }
async function request(url, body) {
    const r = await fetch(url, body === undefined ? {} : { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(body) });
    const data = await r.json();
    if (!r.ok)
        throw Error(data.error || "Workbench request failed.");
    return data;
}
function box(id) {
    const c = $(id), rect = c.getBoundingClientRect(), w = rect.width, h = rect.height;
    if (w < 1 || h < 1)
        return null;
    const ratio = Math.min(2, window.devicePixelRatio || 1);
    const bw = Math.round(w * ratio), bh = Math.round(h * ratio);
    if (c.width !== bw || c.height !== bh) {
        c.width = bw;
        c.height = bh;
    }
    const ctx = c.getContext("2d");
    ctx.setTransform(bw / w, 0, 0, bh / h, 0, 0);
    ctx.clearRect(0, 0, w, h);
    return { ctx, w, h };
}
function stroke(ctx, x1, y1, x2, y2, color, width = 1) {
    ctx.beginPath();
    ctx.moveTo(x1, y1);
    ctx.lineTo(x2, y2);
    ctx.strokeStyle = color;
    ctx.lineWidth = width;
    ctx.stroke();
}
function caption(ctx, text, x, y, color, align = "left") {
    ctx.font = "11px Consolas, monospace";
    ctx.textAlign = align;
    ctx.fillStyle = color;
    ctx.fillText(text, x, y);
}
function model() {
    const sample=last.at(-1), measured=(sample || preview);
    const fault=last.find(r => r.decision==="STOP" || r.decision==="DEGRADED_APPROVED" ||
        Object.values(r.joints || {}).some(j => j.status === "DEGRADED_APPROVED" || j.status === "STOP"));
    lab.update(measured && {
        pose:measured.pose, contacts:measured.contacts, support:measured.support, two:twoMode(), source:$("scene-mode").textContent,
        states:{left:sample?.joints?.left_ankle?.status || sample?.decision, right:sample?.joints?.right_ankle?.status},
        seq:sample?.seq, first:last[0]?.seq, last:live.manifest?.requested_intervals, fault:fault?.seq,
        session:live.id || JSON.stringify([twoMode(),$("offset").value,$("direction").value]),
        initialPose:preview?.pose, model:sample ? live.model : preview?.model
    });
    lab.setPlaying(!feedLost && live.status === "running");
    const area = box("model");
    if (!area)
        return;
    const { ctx, w, h } = area, current = last.at(-1), pose = current?.pose || preview?.pose;
    const scale = (h - 44) / 1.76, ground = h - 33;
    const x = v => w * .48 + v * scale, z = v => ground - v * scale;
    ctx.lineCap = "butt";
    for (let px = x(0) % (scale * .25); px < w; px += scale * .25)
        stroke(ctx, px, 8, px, ground, "#1d3d40");
    for (let j = 0; j <= 7; j++)
        stroke(ctx, 0, z(j * .25), w, z(j * .25), "#1d3d40");
    stroke(ctx, 0, ground, w, ground, "#5e8d82");
    for (let j = 0; j <= 3; j++) {
        const y = z(j * .5);
        caption(ctx, j * .5 + " m", 17, y - 4, "#88aaa1");
    }
    if (!pose) {
        caption(ctx, "Waiting for verified model geometry", w / 2, h / 2, "#c1d7cd", "center");
        return;
    }
    const geo = Object.fromEntries(pose.map(p => [p.name, p]));
    for (const side of ["right", "torso", "left"]) {
        for (const p of pose.filter(g => g.name.startsWith(side))) {
            const col = side === "left" ? "#66dbb6" : side === "right" ? "#eac086" : "#d0ddd8";
            ctx.lineCap = "round";
            const width = Math.max(2, 2 * p.r * scale), ax = x(p.x1), ay = z(p.z1), bx = x(p.x2), by = z(p.z2);
            stroke(ctx, ax, ay, bx, by, "#172b2c", width + 2);
            stroke(ctx, ax, ay, bx, by, col, width);
            stroke(ctx, ax - 1, ay, bx - 1, by, "#ffffff45", Math.max(1, width * .28));
            if (side !== "torso" && !p.name.endsWith("foot")) {
                ctx.fillStyle = "#254a46";
                ctx.beginPath();
                ctx.arc(bx, by, Math.max(2, width * .22), 0, 2 * Math.PI);
                ctx.fill();
            }
        }
    }
    const roomy = w > 485;
    for (const side of ["left", "right"]) {
        const p = geo[side + "_foot"];
        if (!p)
            continue;
        const sign = side === "left" ? 1 : -1, col = side === "left" ? "#7aebc7" : "#f0c38e";
        const sx = x(p.x2), sy = z(p.z2), direction = sign * (roomy ? 1 : .64);
        const ex = w * .50 + direction * Math.min(w * .28, 192), ey = ground - (side === "left" ? h * .49 : h * .30);
        ctx.lineCap = "butt";
        stroke(ctx, sx, sy, sx + direction * 22, ey, col);
        stroke(ctx, sx + direction * 22, ey, ex, ey, col);
        const pointX = ex + (sign > 0 ? 1 : -1);
        caption(ctx, twoMode() ? side.toUpperCase() + " VIRTUAL ANKLE" : side === "left" ? "VIRTUAL ANKLE" : "BIOLOGICAL SIDE", pointX, ey - 7, col, sign > 0 ? "right" : "left");
        if (current) {
            const label = current[side + "_contact"] ? "contact" : "no contact";
            caption(ctx, fmt(current[side], 1, " N") + " · " + label, pointX, ey + 15, "#c3dad0", sign > 0 ? "right" : "left");
        }
    }
}
function chart(id, series, { limit = null, windowRange = null, command = false } = {}) {
    const a = box(id);
    if (!a)
        return;
    const { ctx, w, h } = a, L = 40, R = 12, T = 13, B = 24;
    const vals = series.flatMap(s => s.data.map(r => r[s.key]).filter(Number.isFinite));
    const xmax = Math.max(2.6, ...series.map(s => s.data.at(-1)?.t || 0)), min = command ? -.5 : 0;
    const max = command ? .5 : Math.max(300, Math.ceil(Math.max(limit || 0, ...vals) / 100) * 100);
    const X = t => L + t / xmax * (w - L - R), Y = v => h - B - (v - min) / (max - min) * (h - T - B);
    if (windowRange) {
        ctx.fillStyle = "#eaf4ee";
        ctx.fillRect(X(windowRange[0]), T, X(windowRange[1]) - X(windowRange[0]), h - T - B);
    }
    for (let i = 0; i <= (command ? 2 : 3); i++) {
        const val = min + (max - min) * i / (command ? 2 : 3), y = Y(val);
        stroke(ctx, L, y, w - R, y, "#dbe5df");
        caption(ctx, command ? val.toFixed(1) : val.toFixed(0), L - 7, y + 4, "#566b64", "right");
    }
    for (const t of [0, .5, 1, 1.5, 2, 2.5])
        caption(ctx, t.toFixed(1) + "s", X(t), h - 5, "#566b64", "center");
    if (Number.isFinite(limit)) {
        ctx.setLineDash([4, 4]);
        stroke(ctx, L, Y(limit), w - R, Y(limit), "#79867e", 1.3);
        ctx.setLineDash([]);
    }
    for (const s of series) {
        ctx.setLineDash(s.pattern || []);
        ctx.beginPath();
        let connected = false;
        for (const row of s.data) {
            const y = row[s.key];
            if (!Number.isFinite(y)) {
                connected = false;
                continue;
            }
            if (connected)
                ctx.lineTo(X(row.t), Y(y));
            else
                ctx.moveTo(X(row.t), Y(y));
            connected = true;
        }
        ctx.strokeStyle = s.color;
        ctx.lineWidth = 2;
        ctx.lineJoin = "round";
        ctx.stroke();
    }
    ctx.setLineDash([]);
    if (!vals.length)
        caption(ctx, "Awaiting approved intervals", w / 2, h / 2, "#62796f", "center");
}
function charts() {
    if (view === "live") {
        model();
        chart("forces", [{ data: last, key: "left", color: colors.left }, { data: last, key: "right", pattern: [7, 3], color: colors.right }], { limit: live.envelope_n });
        const commands = [{ data: last, key: "command", color: colors.left }];
        if (twoMode()) commands.push({ data: last, key: "right_command", pattern: [7, 3], color: colors.right });
        chart("commands", commands, { command: true });
    }
    else if (comparison) {
        chart("comparison-plot", comparison.arms.filter(a => ["A", "B", "C"].includes(a.arm)).map(a => ({ data: a.samples, key: "right", color: colors[a.arm], pattern: ({ A: [2, 3], B: [7, 3], C: [] })[a.arm] })), { limit: comparison.summary.envelope_n, windowRange: comparison.summary.window_s });
    }
}
function render() {
    const s = live, row = last.at(-1), valid = last.findLast(a => ["APPROVED", "DEGRADED_APPROVED"].includes(a.decision)), running = active(s.status), final = !running && s.status !== "idle";
    if (s.id) $("roles").value = s.config.roles || "one-prosthesis";
    setArmChoices();
    const two = twoMode();
    if (s.id) {
        if (two) $("direction").value = s.config.direction;
        for (const k of ["arm", "profile", "offset", "degraded"])
            $(k).value = String(s.config[k]);
        $("policy-budget").value = String(s.config.policy_budget_ms);
    }
    for (const k of ["roles", "direction", "arm", "profile", "offset", "degraded", "policy-budget"])
        $(k).disabled = !!s.id || busy;
    for (const id of ["movement","right-command-row","left-state-row","right-state-row","joint-legend","stop-left","stop-right"])
        $(id).hidden = !two;
    $("stop-policy").hidden = two;
    if (two) {
        $("profile").value = "restricted";
        $("policy-budget").value = "50";
        $("profile").disabled = $("policy-budget").disabled = true;
    }
    if (two && targetOnline) txt("target-label", "QNX target online");
    txt("right-role", two ? "Right · virtual ankle" : "Right · biological driver");
    $("commands").setAttribute("aria-label", two ? "Left and right approved virtual ankle commands over simulation time" : "Approved virtual ankle command over simulation time");
    $("forces").setAttribute("aria-label", two ? "Left and right foot normal forces with the common synthetic envelope" : "Left and right foot normal forces and the right foot envelope");
    updatePreviewStatus();
    txt("command-heading", two ? "Approved ankle commands" : "Approved ankle command");
    txt("profile-label", two ? "Synthetic envelope on each foot" : "Synthetic right-foot envelope");
    txt("force-envelope", two ? "Both foot envelopes" : "Right envelope");
    txt("limit-label", two ? "Each foot force limit" : "Right force limit");
    txt("command-label", two ? "Left ankle command" : "Approved command");
    txt("driver-description", two ? "Both ankles take approved commands. The hip and knee drivers stay fixed." : "The right-side posture driver stays fixed across controllers.");
    if (view === "live") {
        txt("view-label", two ? "Two prostheses (preview)" : "Native control experiment");
        txt("intro", two ? "Inspect both virtual ankle commands during the weight shift." : "Inspect the weight shift as the QNX controller drives the virtual left ankle.");
    }
    $("start").disabled = !!s.id || busy || !targetOnline || feedLost;
    $("stop").disabled = !running || busy;
    $("stop").hidden = final;
    $("reset").hidden = !final;
    $("reset").disabled = busy;
    $("fault").disabled = s.status !== "running" || s.fault_pending || busy;
    $("stop-policy").disabled = $("fault").disabled || s.policy_killed;
    for (const side of ["left","right"]) {
        const joint = row?.joints?.[side+"_ankle"];
        $("stop-"+side).disabled = $("fault").disabled || (s.stopped_legs || []).includes(side) || joint?.status === "DEGRADED_APPROVED";
        txt(side+"-state", joint ? joint.status + " · " + joint.reason : "—");
    }
    txt("right-command", fmt(row?.right_command, 4));
    $("export-live").hidden = !s.id || !final;
    txt("state", s.status.charAt(0).toUpperCase() + s.status.slice(1));
    $("state").className = "pill " + s.status;
    txt("progress", s.id ? (s.steps ?? 0) + " solver steps" : "Waiting to start");
    txt("reason", s.native_fault_confirmed ? "Native supervisor STOP · " + s.reason + ". Host physics is latched." : s.reason || "");
    txt("scene-mode", feedLost ? "FEED DISCONNECTED · LAST FRAME" : row ? (s.status === "running" ? "LIVE · QNX TARGET" : s.status.toUpperCase() + " · LAST FRAME") : (preview ? (two ? "STAGE C STARTING POSE · HOST-ONLY" : "G3 STARTING POSE · RECORDED") : "WAITING FOR MODEL"));
    txt("clock", fmt(row?.t, 2, " s"));
    txt("last-time", fmt(valid?.t, 3, " s"));
    txt("left", fmt(row?.left, 1, " N"));
    txt("right", fmt(row?.right, 1, " N"));
    txt("phase", row?.phase || "—");
    txt("decision", row?.decision || "—");
    txt("command", fmt(row?.command, 4));
    txt("pitch", fmt(row?.pitch, 4, " rad"));
    txt("pitch-rate", fmt(row?.pitch_rate, 4, " rad/s"));
    txt("support", fmt(row?.support, 2, " N"));
    txt("guest-time", fmt(row?.guest_service_ms, 3, " ms"));
    txt("host-time", fmt(row?.host_rtt_ms, 3, " ms"));
    txt("frame-id", s.id || "Side view");
    txt("session", s.id || "—");
    txt("guest-phase", row?.guest_phase_source === "policy" ? row.guest_phase + " (policy)" : row?.guest_phase || "—");
    txt("envelope", fmt(s.envelope_n, 2, " N"));
    charts();
}
function applyState(s, incremental) {
    if (!incremental || s.id !== live.id)
        last = s.samples.slice();
    else {
        const seq = last.at(-1)?.seq || 0;
        last.push(...s.samples.filter(r => r.seq > seq));
    }
    live = s;
    render();
}
async function loadPreview() {
    const token = ++previewToken;
    try {
        const data = await request("/api/preview?" + new URLSearchParams({offset: $("offset").value, roles: $("roles").value, direction: $("direction").value}));
        if (token === previewToken) {
            preview = data;
            render();
        }
    }
    catch (e) {
        if (token === previewToken) {
            preview = null;
            notice(e.message);
            render();
        }
    }
}
async function poll() {
    const token = pollToken, was = live.id, seq = last.at(-1)?.seq || 0;
    try {
        const s = await request("/api/live?after=" + seq + "&id=" + encodeURIComponent(was || ""));
        if (token === pollToken && !busy) {
            if (feedLost) {
                feedLost = false;
                notice("");
            }
            applyState(s, Boolean(seq) && s.id === was);
        }
    }
    catch (e) {
        feedLost = true;
        notice("Workbench connection lost. Displaying the last received frame.");
        render();
    }
    setTimeout(poll, active(live.status) ? 240 : 1100);
}
async function health() {
    try {
        const info = await request("/api/health");
        targetOnline = info.online;
        $("target").classList.toggle("online", info.online);
        txt("target-label", info.online ? "QNX " + info.version + " · verified" : info.checking ? "Checking QNX target" : "QNX target offline");
        txt("health-detail", info.detail);
        $("login").hidden = info.online || info.checking;
        render();
    }
    catch (e) {
        targetOnline = false;
        txt("target-label", "Workbench offline");
        $("target").classList.remove("online");
        render();
    }
}
async function action(name) {
    if (busy)
        return;
    busy = true;
    pollToken++;
    notice("");
    render();
    try {
        const body = name === "start" ? { arm: $("arm").value, profile: $("profile").value,
            offset: Number($("offset").value), degraded: $("degraded").value === "true",
            policy_budget_ms: Number($("policy-budget").value), roles: $("roles").value,
            ...(twoMode() ? {direction: $("direction").value} : {}) } : {};
        const data = await request("/api/" + name, body);
        if ("samples" in data)
            applyState(data, false);
        if (name === "check" || name === "login")
            setTimeout(health, 1400);
    }
    catch (e) {
        notice(e.message);
    }
    finally {
        busy = false;
        pollToken++;
        render();
    }
}
function cellRow(values, selected = false) {
    const tr = document.createElement("tr");
    if (selected)
        tr.className = "selected";
    for (const value of values) {
        const td = document.createElement("td");
        td.textContent = value;
        tr.append(td);
    }
    return tr;
}
function fact(dl, label, value) {
    const group = document.createElement("div"), dt = document.createElement("dt"), dd = document.createElement("dd");
    dt.textContent = label;
    dd.textContent = value;
    group.append(dt, dd);
    dl.append(group);
}
function showComparison(c) {
    const s = c.summary;
    $("arm-cards").replaceChildren();
    for (const arm of c.arms.filter(a => ["A", "B", "C"].includes(a.arm))) {
        const card = document.createElement("section"), name = document.createElement("span"), value = document.createElement("strong"), label = document.createElement("small");
        card.className = "arm-card arm-" + arm.arm;
        name.textContent = names[arm.arm];
        value.textContent = fmt(arm.metrics.right_peak_resultant_n, 2, " N");
        label.textContent = "Peak right resultant";
        card.append(name, value, label);
        $("arm-cards").append(card);
    }
    txt("score", s.all_rules_met + " / " + s.total_comparisons + " pairs");
    txt("conclusion", s.conclusion);
    $("pair-rules").replaceChildren();
    for (const pair of s.selected_comparisons)
        fact($("pair-rules"), "C versus " + pair.baseline, pair.across_metric_improvement ? "Criteria met" : "Criteria missed");
    txt("window", "Shaded scoring window " + s.window_s.map(t => t.toFixed(2)).join("–") + " s · Right envelope " + fmt(s.envelope_n, 2, " N") + " · " + c.arms[0].samples.length + " samples per arm");
    $("arm-rows").replaceChildren();
    $("extra-rows").replaceChildren();
    for (const arm of c.arms) {
        const m = arm.metrics;
        $("arm-rows").append(cellRow([names[arm.arm], fmt(m.right_peak_resultant_n, 2), fmt(m.normal_excess_integral_n_s, 3), fmt(m.rms_support_x_n, 3), m.physics_steps], arm.arm === "C"));
        $("extra-rows").append(cellRow([names[arm.arm], m.termination, fmt(m.peak_abs_support_x_n, 3), fmt(m.peak_abs_command, 3), fmt(m.peak_slew_per_s, 2), m.saturated_samples], arm.arm === "C"));
    }
    txt("timing-status", c.timing.status === "FAIL" ? "Some scheduled releases missed 10 ms." : "Scheduled deadline result · " + c.timing.status);
    $("timing-table").replaceChildren();
    for (const [key, label] of [["idle", "Idle guest"], ["loaded", "Loaded guest"]]) {
        const pool = c.timing[key], title = document.createElement("strong"), dl = document.createElement("dl");
        dl.className = "facts";
        title.textContent = label;
        fact(dl, "On time", pool.on_time + " / " + pool.scheduled);
        fact(dl, "Host cycle p99", fmt(pool.metrics_ns.host_cycle_from_release_ns.p99 / 1e6, 3, " ms"));
        fact(dl, "Hard watchdog timeouts", pool.hard_timeouts);
        $("timing-table").append(title, dl);
    }
    txt("source-detail", s.completed_scored + " completed trajectories · " + s.scored_approvals.toLocaleString("en-US") + " scored approvals · revision " + c.provenance.git_sha.slice(0, 10));
    $("comparison-loading").hidden = true;
    $("cdata").hidden = false;
    charts();
}
async function loadComparison() {
    const token = ++compareToken, query = new URLSearchParams({ profile: $("cprofile").value, offset: $("coffset").value, repeat: $("repeat").value });
    $("comparison-loading").hidden = false;
    txt("comparison-loading", "Reading the frozen measurements…");
    $("cdata").hidden = true;
    try {
        const data = await request("/api/comparison?" + query);
        if (token !== compareToken)
            return;
        comparison = data;
        $("export-comparison").href = "/export/comparison.json?" + query;
        showComparison(data);
    }
    catch (e) {
        if (token === compareToken) {
            comparison = null;
            txt("comparison-loading", e.message);
        }
    }
}
function updatePreviewStatus() {
    $("preview-running").hidden = !(view === "compare" && live.config?.roles === "two-prosthesis" && active(live.status));
}
function selectView() {
    view = location.hash === "#comparison" ? "compare" : "live";
    const isLive = view === "live";
    updatePreviewStatus();
    $("live").hidden = !isLive;
    $("compare").hidden = isLive;
    $("nav-live").removeAttribute("aria-current");
    $("nav-compare").removeAttribute("aria-current");
    $("nav-" + view).setAttribute("aria-current", "page");
    txt("view-label", isLive ? "Native control experiment" : "Frozen G3 study");
    txt("title", isLive ? "Weight shift" : "Controller comparison");
    txt("intro", isLive ? "Inspect the weight shift as the QNX controller drives the virtual left ankle." : "Compare measured transfers from matched starting states across six native controllers.");
    if (isLive) {
        render();
    }
    else {
        if (comparison)
            showComparison(comparison);
        else
            loadComparison();
    }
}
for (const el of document.querySelectorAll(".offset"))
    for (const n of [-.025, -.0125, 0, .0125, .025]) {
        const opt = new Option((n > 0 ? "+" : "") + n + " m/s", String(n), n === 0, n === 0);
        el.add(opt);
    }
for (const name of ["start", "stop", "reset", "fault", "stop-policy", "stop-left", "stop-right", "login", "check"])
    $(name).addEventListener("click", () => action(name));
for (const name of ["cprofile", "coffset", "repeat"])
    $(name).addEventListener("change", loadComparison);
for (const id of ["offset","roles","direction"])
    $(id).addEventListener("change", () => { preview = null; render(); loadPreview(); });
$("nav-live").onclick = () => { location.hash = "live"; };
$("nav-compare").onclick = () => { location.hash = "comparison"; };
window.addEventListener("hashchange", selectView);
window.addEventListener("resize", charts);
selectView();
loadPreview();
poll();
health();
setInterval(health, 5000);
