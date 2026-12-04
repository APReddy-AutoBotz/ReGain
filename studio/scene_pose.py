"""Read-only geometry for the live viewport and verified native command replays."""
import mujoco
import numpy as np

from studio.live import _config, _pose, _restore


def model_scale(plant):
    """Body mass and downward gravity from the compiled model that supplied the pose."""
    return {"mass_kg": float(mujoco.mj_getTotalmass(plant.model)),
            "gravity_m_s2": float(-plant.model.opt.gravity[2]), "weight_n": float(plant.weight_n)}


def scene_contacts(plant, observation=None):
    """Place each net foot reaction at the normal-force-weighted floor contact point."""
    weighted = {side: np.zeros(2) for side in ("left", "right")}
    weights = dict.fromkeys(weighted, 0.0)
    wrench = np.zeros(6)
    for i, contact in enumerate(plant.data.contact):
        a, b = contact.geom
        if contact.efc_address < 0 or plant.floor not in (a, b):
            continue
        side = plant.feet.get(b if a == plant.floor else a)
        if side is not None:
            mujoco.mj_contactForce(plant.model, plant.data, i, wrench)
            weights[side] += wrench[0]
            weighted[side] += wrench[0] * contact.pos[[0, 2]]
    if observation is None:
        forces = plant.ground_forces()[0]
    else:
        forces = {side: observation[side]["ground_force_vector_n"] for side in weighted}
    return {side: {"force": list(forces[side]),
                   "point": (weighted[side] / weights[side]).tolist() if weights[side] > 0 else None}
            for side in weighted}


def scene_frame(plant, observation=None):
    return {"pose": _pose(plant), "contacts": scene_contacts(plant, observation),
            "support": float(plant.data.joint("rootx").qfrc_applied[0])}


def one_limb_preview(offset):
    plant, receipt = _restore(_config({"offset": offset})["offset"])
    return {**scene_frame(plant), "model": model_scale(plant),
            "source": "Recorded G3 conditioned starting pose", **receipt}
