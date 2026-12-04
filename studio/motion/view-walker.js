import {Walker} from "./solver.js";

// Only pose publication is extended. The worker uses Walker's original step,
// solve, sensor reads, portable policies and command approval in both views.
export class ViewWalker extends Walker {
  constructor(mj, policy, input) {
    super(mj, policy, input);
    const names = ["torso", ...["left", "right"].flatMap(side =>
      ["thigh", "leg", "foot"].map(part => side + "_" + part))];
    this.displayGeoms = names.map(name => ({
      name, id:mj.mj_name2id(this.model, mj.mjtObj.mjOBJ_GEOM.value, name)
    }));
    this.displayModel = {
      mass_kg:mj.mj_getTotalmass(this.model), gravity_m_s2:-this.model.opt.gravity[2], weight_n:this.weight
    };
  }

  pose() {
    const pose = super.pose();
    const {geom_xmat:rotation, geom_xpos:position} = this.data;
    const segments = this.displayGeoms.map(({name,id}) => {
      const radius = this.model.geom_size[3*id], half = this.model.geom_size[3*id+1];
      const x = position[3*id], z = position[3*id+2];
      const dx = half*rotation[9*id+2], dz = half*rotation[9*id+8];
      return {name, r:radius, x1:x-dx, z1:z-dz, x2:x+dx, z2:z+dz};
    });
    return {...pose, segments, contacts:this.displayContacts(), model:this.displayModel};
  }

  displayContacts() {
    const feet = [0,1].map(() => ({force:[0,0,0], weighted:[0,0], normal:0}));
    const contacts = this.data.contact;
    const wrench = new this.mj.DoubleBuffer(6);
    try {
      for (let i=0; i<contacts.size(); i++) {
        const contact = contacts.get(i);
        try {
          const onSecond = contact.geom1 === this.floor;
          if (contact.efc_address < 0 || (!onSecond && contact.geom2 !== this.floor)) continue;
          const foot = feet[this.feet.indexOf(onSecond ? contact.geom2 : contact.geom1)];
          if (!foot) continue;
          this.mj.mj_contactForce(this.model, this.data, i, wrench);
          const w = wrench.GetView(), basis = contact.frame;
          for (let axis=0; axis<3; axis++) {
            const f = basis[axis]*w[0] + basis[3+axis]*w[1] + basis[6+axis]*w[2];
            foot.force[axis] += onSecond ? f : -f;
          }
          foot.normal += w[0];
          foot.weighted[0] += w[0]*contact.pos[0];
          foot.weighted[1] += w[0]*contact.pos[2];
        } finally { contact.delete(); }
      }
    } finally {
      wrench.delete();
      contacts.delete();
    }
    return Object.fromEntries(["left","right"].map((side,i) => {
      const {force,weighted,normal} = feet[i];
      return [side, {force, point:normal>0 ? weighted.map(sum=>sum/normal) : null}];
    }));
  }
}
