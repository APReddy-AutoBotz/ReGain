import loadMuJoCo from "./mujoco.js";
import {Walker, presetMidpoints} from "./solver.js";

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
      const {lossCycle, loadN, brakeNm, delayMs=0, riseMs=0, profile="linear", brakeReference="off"} = device;
      if (!Number.isInteger(lossCycle) || lossCycle < 20 || lossCycle > 210 || ![0,25,50].includes(loadN))
        throw Error("Invalid sensor-loss configuration");
      const comparingBrakes = brakeNm !== undefined;
      if (comparingBrakes && ![0,2,4,8].includes(brakeNm)) throw Error("Invalid brake capacity");
      const validTime = ms => Number.isInteger(ms) && ms>=0 && ms<=500 && ms%10===0;
      const profiles=[...Object.keys(presetMidpoints),"custom"];
      const matchedProfiles=profiles.includes(brakeReference);
      const midpointPct=profile==="custom" ? device.midpointPct : presetMidpoints[profile];
      const referenceMidpointPct=brakeReference==="custom" ? device.referenceMidpointPct : presetMidpoints[brakeReference];
      const validPercent = pct => Number.isInteger(pct) && pct>=1 && pct<=99;
      if (!validTime(delayMs) || !validTime(riseMs) || !profiles.includes(profile) ||
          !validPercent(midpointPct) || (matchedProfiles && !validPercent(referenceMidpointPct)) ||
          !(matchedProfiles || ["off","immediate","step"].includes(brakeReference)) ||
          (!comparingBrakes && (delayMs || riseMs || profile!=="linear" || brakeReference!=="off")))
        throw Error("Invalid brake comparison");
      const {quarters,smoothRise=false}=device;
      if (typeof smoothRise!=="boolean" || (smoothRise && !quarters)) throw Error("Smooth rise requires shared quarter strengths");
      if (quarters!==undefined) {
        const validPair = pair => Array.isArray(pair) && pair.length===2 &&
          validPercent(pair[0]) && pair[0]<=midpointPct && validPercent(pair[1]) && pair[1]>=midpointPct;
        if (!comparingBrakes || profile!=="custom" || brakeReference!=="custom" ||
            midpointPct!==referenceMidpointPct || !validPair(quarters?.reference) || !validPair(quarters?.selected))
          throw Error("Quarter strengths must share a midpoint and increase or hold during each rise");
        if (smoothRise && quarters.selected.some((v,i)=>v!==quarters.reference[i]))
          throw Error("Smooth and straight rises must use the same strengths");
      }
      // Sample the capacity plot between physics steps even for a 10 ms rise.
      const capacitySamplesPerStep=smoothRise ? 4 : 1;
      const run = (cut,capacity,delay,rise=0,midpointPct=50,quarterStrengths,smooth=false) => plant.solve(direction,[null,null],
        {lossCycle,loadN,cut,brakeNm:capacity,delayMs:delay,riseMs:rise,midpointPct,quarterStrengths,smoothRise:smooth,
          recordCapacity:matchedProfiles,capacitySamplesPerStep});
      const baseDelay = matchedProfiles || brakeReference==="step" ? delayMs : 0;
      const reference = matchedProfiles ? run(true,brakeNm,delayMs,riseMs,referenceMidpointPct,quarters?.reference) :
        run(comparingBrakes,brakeReference==="off" ? 0 : brakeNm,baseDelay);
      const trial = run(true,brakeNm,delayMs,riseMs,midpointPct,quarters?.selected,smoothRise);
      // For a rise, isolate its contribution with an abrupt brake at the same delay.
      // With no rise, the timing comparison isolates the delay relative to signal loss.
      const timingDelay = riseMs ? delayMs : 0;
      let timingReference = trial;
      if (!matchedProfiles && brakeNm && (riseMs || delayMs)) timingReference = brakeReference!=="off" && baseDelay===timingDelay
        ? reference : run(true,brakeNm,timingDelay);
      const angleAtLoss = trial[lossCycle].angles[0];
      let excursion = 0, peakTime = 0, separation = 0, referenceExcursion = 0, timingExcursion = 0;
      for (let cycle=lossCycle+1; cycle<trial.length; cycle++) {
        trial[cycle].leftSubsteps.forEach((angle,i) => {
          const travel = Math.abs(angle-angleAtLoss);
          if (travel > excursion) {
            excursion=travel;
            peakTime=((cycle-lossCycle-1)*4+i+1)*plant.dt;
          }
          const referenceAngle = reference[cycle].leftSubsteps[i];
          referenceExcursion = Math.max(referenceExcursion,Math.abs(referenceAngle-angleAtLoss));
          timingExcursion = Math.max(timingExcursion,Math.abs(timingReference[cycle].leftSubsteps[i]-angleAtLoss));
          separation = Math.max(separation,Math.abs(angle-referenceAngle));
        });
      }
      const measurement={lossCycle,loadN,brakeNm,delayMs,riseMs,profile,matchedProfiles,brakeReference,timingExcursion,
                         midpointPct,referenceMidpointPct,quarters,smoothRise,capacitySamplesPerStep,
                         angleAtEngagement:trial[lossCycle+delayMs/10].angles[0],
                         angleAtLoss,excursion,peakTime,separation,referenceExcursion,weightN:plant.weight,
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
