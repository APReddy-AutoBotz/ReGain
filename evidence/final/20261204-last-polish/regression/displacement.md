# Motion in the left-controller-stop recording

In the 260 retained observations of `two-f-kill-left-1`, the torso centre moved at most **20.774 mm from its starting position**, and each hip moved at most **16.666 mm**. The maximum distance between any two recorded observations was **34.247 mm for the torso** and **26.431 mm for each hip**. These distances describe the planar model in world coordinates. [Source archive](../../20261204-poses/poses.json.gz) · [Full-precision coordinates and cycle pairs](displacement.json)

| Point and interval | Δ forward (mm) | Δ up (mm) | Distance (mm) |
| --- | ---: | ---: | ---: |
| Torso centre, start to farthest sample (cycles 1–84) | −16.519 | −12.597 | 20.774 |
| Torso centre, widest excursion (84–196) | +32.260 | +11.495 | 34.247 |
| Torso centre, start to finish (1–260) | +13.942 | −1.040 | 13.980 |
| Each hip, start to farthest sample (1–83) | −10.996 | −12.523 | 16.666 |
| Each hip, widest excursion (83–195) | +23.813 | +11.468 | 26.431 |
| Each hip, start to finish (1–260) | +11.227 | −0.997 | 11.271 |

The torso centre is the midpoint of the torso capsule axis. Each hip hinge is the proximal endpoint of its thigh. Each sample describes the observation before that cycle's command. The calculation uses the Euclidean norm in the forward–vertical (X–Z) plane and excludes illustrative sideways separation. Both hips have the same sagittal motion at the reported precision. Over all samples, the torso's forward range is 32.260 mm and its vertical range is 12.631 mm. Each hip spans 24.111 mm forward and 12.635 mm vertically.

Run `python -B evidence/final/20261204-last-polish/regression/measure-displacement.py` from the checkout to reproduce these results from the retained poses. Exit 0. [Calculation](measure-displacement.py)
