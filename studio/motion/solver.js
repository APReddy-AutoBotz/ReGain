// The browser host advances the same Walker plant as experiments/transfer.py.
// Only commands accepted by both portable guards reach the ankle actuators.
const sides = ["left", "right"];
const clamp = (value, limit) => Math.max(-limit, Math.min(limit, value));

export const presetMidpoints = Object.freeze({early:75, linear:50, late:25});

// Slopes are percent capacity per quarter of elapsed rise. A flat interval
// flattens both its tangents. The end slopes match the delay and final hold.
function smoothSlopes(levels) {
  return levels.map((value,i) => {
    if (i===0 || i===levels.length-1) return 0;
    const left=value-levels[i-1], right=levels[i+1]-value;
    return left && right ? 2*left*right/(left+right) : 0;
  });
}

// Two quadratic segments meet at the requested strength with the same slope.
// Limiting that slope keeps each segment increasing, even near the slider ends.
export function brakeFraction(u, percent) {
  if (percent===50) return u;
  if (percent===75) return u*(2-u);
  if (percent===25) return u*u;
  const p = percent/100;
  const tangent = Math.min(0.25, p, 1-p);
  if (u<=0.5) {
    const v = 2*u;
    return 2*(1-v)*v*(p-tangent) + v*v*p;
  }
  const v = 2*u-1;
  return (1-v)*(1-v)*p + 2*(1-v)*v*(p+tangent) + v*v;
}

export class Walker {
  constructor(mj, policy, input) {
    this.mj = mj;
    this.policy = policy;
    this.input = input;
    const model = this.model = mj.MjModel.from_xml_string(input.xml);
    this.data = new mj.MjData(model);
    this.wrench = new mj.DoubleBuffer(6);
    const id = (type, name) => {
      const index = mj.mj_name2id(model, mj.mjtObj["mjOBJ_" + type].value, name);
      if (index < 0) throw Error("Missing model element " + name);
      return index;
    };
    this.axis = {};
    for (const name of ["rootx", "rooty", ...sides.flatMap(s => ["hip","knee","ankle"].map(j => s+"_"+j))]) {
      const j = id("JOINT", name);
      this.axis[name] = {j, q: model.jnt_qposadr[j], v: model.jnt_dofadr[j]};
      if (!name.startsWith("root")) {
        const actuator = id("ACTUATOR", name);
        Object.assign(this.axis[name], {actuator, gear: model.actuator_gear[6 * actuator]});
      }
    }
    this.floor = id("GEOM", "floor");
    this.feet = sides.map(side => id("GEOM", side + "_foot"));
    this.body = id("BODY", "torso");
    this.torso = id("GEOM", "torso");
    this.weight = mj.mj_getTotalmass(model) * -model.opt.gravity[2];
    this.dt = model.opt.timestep;
    this.unbrakedFriction = model.dof_frictionloss[this.axis.left_ankle.v];
  }

  loads() {
    const totals = [[0,0,0], [0,0,0]], grounded = [false, false];
    const contacts = this.data.contact;
    try {
      for (let index = 0; index < contacts.size(); index++) {
        const c = contacts.get(index);
        try {
          if (c.efc_address < 0 || (c.geom1 !== this.floor && c.geom2 !== this.floor)) continue;
          const onSecond = c.geom1 === this.floor;
          const side = this.feet.indexOf(onSecond ? c.geom2 : c.geom1);
          if (side < 0) throw Error("A body segment touched the floor");
          this.mj.mj_contactForce(this.model, this.data, index, this.wrench);
          const w = this.wrench.GetView(), basis = c.frame;
          for (let k = 0; k < 3; k++) {
            totals[side][k] += (onSecond ? 1 : -1) * (basis[k]*w[0] + basis[3+k]*w[1] + basis[6+k]*w[2]);
          }
          grounded[side] = true;
        } finally { c.delete(); }
      }
    } finally { contacts.delete(); }
    return {normal: totals.map(f => f[2]), resultant: totals.map(f => Math.hypot(...f)), grounded};
  }

  pose() {
    const d = this.data, m = this.model;
    const end = (geom, sign) => Array.from({length:3}, (_, i) =>
      d.geom_xpos[3*geom+i] + sign*m.geom_size[3*geom+1]*d.geom_xmat[9*geom+3*i+2]);
    const joint = axis => Array.from(d.xanchor.slice(3*axis.j, 3*axis.j+3));
    return {torso: [end(this.torso,-1), end(this.torso,1)], legs: sides.map((side, i) => [
      ...["hip","knee","ankle"].map(name => joint(this.axis[side+"_"+name])),
      end(this.feet[i],-1), end(this.feet[i],1)])};
  }

  step(fraction, commands, torsoLoadN = 0) {
    const d = this.data, a = this.axis;
    const flexion = this.input.movement.flexion_rad;
    for (const [i, side] of sides.entries()) {
      const bend = flexion * (i === 0 ? 1-fraction : fraction);
      for (const [name, target] of [["hip", bend/2], ["knee", -bend]]) {
        const axis = a[side+"_"+name];
        d.ctrl[axis.actuator] = clamp((220*(target-d.qpos[axis.q]) - 12*d.qvel[axis.v])/axis.gear, 1);
      }
      // An open drive supplies no motor torque. Joint damping and contact remain in the plant.
      d.ctrl[a[side+"_ankle"].actuator] = commands === null ? 0 : commands[i];
    }
    d.qfrc_applied[a.rootx.v] = clamp(-350*d.qpos[a.rootx.q] - 65*d.qvel[a.rootx.v],45);
    d.qfrc_applied[a.rooty.v] = 0;
    d.xfrc_applied[6*this.body+2] = -torsoLoadN;
    this.mj.mj_step(this.model,d);
    this.mj.mj_forward(this.model,d);
  }

  solve(direction, stops, device = null) {
    const {mj, model, data:d, policy:p, axis:a} = this;
    const {transfer_steps: transfer, end_hold_steps: hold} = this.input.movement;
    const sig = mj.mjtState.mjSTATE_INTEGRATION.value;
    const state = this.input.states[direction];
    if (!state || state.length !== mj.mj_stateSize(model, sig)) throw Error("Incompatible starting state");
    // The worker reuses its model, including after a braked trial or failed solve.
    model.dof_frictionloss[a.left_ankle.v] = this.unbrakedFriction;
    mj.mj_resetData(model,d);
    mj.mj_setState(model,d,state,sig);
    mj.mj_forward(model,d);
    p.reset_pair();
    const frames = [];
    const endStep = device ? (device.lossCycle + 50)*4 : transfer+hold;
    const engageStep = device?.cut ? (device.lossCycle + (device.delayMs ?? 0)/10)*4 : Infinity;
    const riseSteps = (device?.riseMs ?? 0)/(1000*this.dt);
    const midpointPct = device?.midpointPct ?? 50;
    const levels = device?.quarterStrengths && [0, device.quarterStrengths[0], midpointPct, device.quarterStrengths[1], 100];
    const slopes = device?.smoothRise ? smoothSlopes(levels) : null;
    const linearInterval = levels ? !slopes : midpointPct===50;
    const capacitySamplesPerStep = device?.capacitySamplesPerStep ?? 1;
    const brakeCapacity = sample => {
      if (sample < engageStep || !device?.brakeNm) return 0;
      const fraction = riseSteps ? Math.min(1,(sample-engageStep)/riseSteps) : 1;
      if (levels) {
        const quarter = Math.min(3,Math.floor(4*fraction));
        const u=4*fraction-quarter, delta=levels[quarter+1]-levels[quarter];
        let percent=levels[quarter]+u*delta;
        // Hermite interpolation written as a correction to the straight segment.
        if (slopes) percent+=u*(1-u)*((1-u)*(slopes[quarter]-delta)+u*(delta-slopes[quarter+1]));
        return device.brakeNm*percent/100;
      }
      return device.brakeNm*brakeFraction(fraction,midpointPct);
    };
    let previousCount = null, leftSubsteps = [], capacitySubsteps = [];
    let status = [null,null], commands = [0,0];
    for (let step = 0; step <= endStep; step += 4) {
      const load = this.loads();
      const angles = sides.map(side => d.qpos[a[side+"_ankle"].q]);
      const velocity = sides.map(side => d.qvel[a[side+"_ankle"].v]);
      const pitch = d.qpos[a.rooty.q], comZ = d.subtree_com[3*this.body+2];
      if (![...angles, ...load.normal, ...load.resultant, pitch, comZ].every(Number.isFinite) ||
          Math.abs(pitch) > 0.60 || comZ < 0.55) throw Error("Model left the supported transfer bounds");
      const silent = Boolean(device?.cut && step >= device.lossCycle*4);
      const frame = {pose:this.pose(), angles, force:load.resultant, normal:load.normal, status,
                     commands:silent ? [null,null] : commands, time:step*this.dt, support:d.qfrc_applied[a.rootx.v]};
      if (device) Object.assign(frame, {silent, leftSubsteps});
      if (device?.brakeNm !== undefined) frame.brakeNm = brakeCapacity(step);
      if (device?.recordCapacity) frame.capacitySubsteps = capacitySubsteps;
      frames.push(frame);
      if (step === endStep) break;
      if (silent) {
        commands = null;
        status = [null,null];
      } else {
        const sensedAngles = angles.slice();
        if (device) {
          // 14-bit absolute joint encoder. The first velocity estimate is initialized to zero.
          const counts = 16384, turn = 2*Math.PI;
          const count = Math.floor(angles[0]*counts/turn + 0.5);
          sensedAngles[0] = count*turn/counts;
          velocity[0] = previousCount === null ? 0 : (count-previousCount)*turn/(counts*4*this.dt);
          previousCount = count;
        }
        p.observe(...load.normal, load.resultant[1], ...sensedAngles, ...velocity, pitch,
                d.qvel[a.rooty.v], d.sensordata[0], ...load.grounded);
        const seq = step/4+1;
        status = sides.map((side,i) => p.decide(i, direction.endsWith(side) ? 2 : 3, seq,
                          stops[i] === seq, d.time, comZ, load.resultant[0], this.weight));
        if (status.some(s => s !== 2 && s !== 5)) throw Error("An ankle guard stopped the transfer");
        commands = sides.map((_, i) => p.command(i));
      }
      leftSubsteps = [];
      capacitySubsteps = [];
      for (let sub = 1; sub <= 4; sub++) {
        const end = step+sub;
        if (step >= engageStep && device.brakeNm > 0) {
          // Each quarter of a supported rise is a multiple of the 2.5 ms step.
          // The midpoint is exact on lines, Simpson's rule on quadratics and cubics.
          const midpoint = brakeCapacity(end-0.5);
          const mean = linearInterval ? midpoint : (brakeCapacity(end-1)+4*midpoint+brakeCapacity(end))/6;
          model.dof_frictionloss[a.left_ankle.v] = this.unbrakedFriction + mean;
        }
        if (device?.recordCapacity) {
          for (let i=1;i<=capacitySamplesPerStep;i++) capacitySubsteps.push(brakeCapacity(end-1+i/capacitySamplesPerStep));
        }
        const t = Math.min(1,(step+sub)/transfer);
        const f = t*t*(3-2*t);
        const ramp = Math.min(1,(step+sub)*this.dt/0.20);
        this.step(direction === "right-to-left" ? f : 1-f, commands, (device?.loadN ?? 0)*ramp*ramp*(3-2*ramp));
        if (device) leftSubsteps.push(d.qpos[a.left_ankle.q]);
      }
    }
    return frames;
  }
}
