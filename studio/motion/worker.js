import loadMuJoCo from "./mujoco.js";
import {Walker} from "./solver.js";

async function checked(path) {
  const response = await fetch(path);
  if (!response.ok) throw Error("Could not load " + path);
  return response;
}
async function initialize() {
  const [mj, control, input] = await Promise.all([
    loadMuJoCo(), checked("./controller.wasm").then(r => r.arrayBuffer()).then(bytes => WebAssembly.instantiate(bytes)),
    checked("./walker.json").then(r => r.json())
  ]);
  return new Walker(mj, control.instance.exports, input);
}
let ready;
let baselineDirection, baseline;
self.onmessage = async ({data:{id, direction, stops, device}}) => {
  try {
    const plant = await (ready ??= initialize());
    if (device) {
      const {lossCycle, loadN} = device;
      if (!Number.isInteger(lossCycle) || lossCycle < 20 || lossCycle > 210 || ![0,25,50].includes(loadN))
        throw Error("Invalid sensor-loss configuration");
      const reference = plant.solve(direction,[null,null],{lossCycle,loadN,cut:false});
      const trial = plant.solve(direction,[null,null],{lossCycle,loadN,cut:true});
      const angleAtLoss = trial[lossCycle].angles[0];
      let excursion = 0, peakTime = 0, separation = 0;
      for (let cycle=lossCycle+1; cycle<trial.length; cycle++) {
        trial[cycle].leftSubsteps.forEach((angle,i) => {
          const travel = Math.abs(angle-angleAtLoss);
          if (travel > excursion) {
            excursion=travel;
            peakTime=((cycle-lossCycle-1)*4+i+1)*plant.dt;
          }
          separation=Math.max(separation,Math.abs(angle-reference[cycle].leftSubsteps[i]));
        });
      }
      const measurement={lossCycle,loadN,angleAtLoss,excursion,peakTime,separation,weightN:plant.weight,
                         footLoadN:trial[lossCycle].normal[0]};
      self.postMessage({id,baseline:reference,trial,measurement});
      return;
    }
    if (baselineDirection !== direction) {
      baseline = plant.solve(direction,[null,null]);
      baselineDirection = direction;
    }
    const trial = stops.some(Boolean) ? plant.solve(direction,stops) : baseline;
    self.postMessage({id, baseline, trial});
  } catch (error) { self.postMessage({id, error:String(error.message || error)}); }
};
