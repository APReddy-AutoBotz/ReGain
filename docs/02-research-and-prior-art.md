# Research and prior art

Version 0.2 | Evidence reviewed 28 Nov 2026 | Preliminary desk research, not a systematic review, patent opinion or clinical review.

## Known technical precedent
Mazumder, Hekman and Carloni, A Control Method for Transtibial Prostheses with Bilateral Leg Data, ICORR 2025, DOI 10.1109/ICORR66766.2025.11063099. [PubMed abstract](https://pubmed.ncbi.nlm.nih.gov/40644075/) / [IEEE](https://ieeexplore.ieee.org/abstract/document/11063099). This paper describes using inertial observations from both limbs for control of a tabletop transtibial prototype. Its reported evaluation is not a demonstration that ReGain will improve real-world balance, nor does it establish novelty for bilateral sensing.

The following are research leads, not verified feature gaps: microprocessor knees and powered knees/ankles; echo/contralateral gait control; impaired-limb compensation, load-aware prosthetic control, gait phase estimation, body-state stability proxies, Open Source Leg and open biomechanics simulators. Review publications, product manuals and patents before comparing or naming specific products in the public pitch.

## Powered ankle research
Grabowski and D'Andrea (2013), *Effects of a powered ankle-foot prosthesis on kinetic loading of the unaffected leg during level-ground walking*, https://pmc.ncbi.nlm.nih.gov/articles/PMC3685554/. The study reported reduced peak resultant ground reaction forces on the unaffected limb with a powered ankle versus passive-elastic prostheses. It motivates T15 mechanical control-authority testing; it is not evidence of ReGain performance or clinical benefit for people with an impaired opposite limb. Do not treat published percentages as engineering or clinical targets; verify the exact measures and population before public claims.

## Proposed contribution
Not the invention of bilateral sensing or smart prostheses. The specific research contribution is a reproducible QNX-hosted experimental controller and evaluation framework which distinguishes biological-side capacity from intended gait, considers bilateral loads and body state, and enforces synthetic bounds through an independent command supervisor. Compare against credible controls and publish negative results. No first-in-world claim.

## Mechanics that inform the design
- Ground reaction force (N) is not plantar pressure (Pa); pressure requires an area/distribution model. MVP measures simulated vertical/normal ground force and optionally center of pressure with valid contacts.
- Alternating stance/swing and double support imply phase-dependent loads; equal instantaneous forces are not a stability objective.
- External normal ground force is not equivalent to internal joint/bone stress, pain or injury risk. Synthetic constraints proxy a specific experimental limitation only.
- Projected center of mass, support region and angular velocity are partial stability indicators; dynamic walking needs richer measures. A planar model cannot establish lateral balance, fall risk or clinical benefit.
- A biological leg is not actuated by ReGain. Its synthetic reference policy remains the same under each experiment arm.

## Source register (public)
| Reference | Why used | Caveat |
|---|---|---|
| https://qnx.devpost.com/ | Competition tracks and deadline | Recheck before submission |
| https://qnx.devpost.com/rules | Eligibility, required artifacts, judging and bonus prizes | Sponsor determines eligibility |
| https://www.qnx.com/getqnx | Noncommercial QNX access | User accepts terms |
| https://www.qnx.com/developers/docs/qnxeverywhere/com.qnx.doc.target_images/topic/qsti_qemu/about.html | QSTI requirements | Host package support matters |
| https://qnx.github.io/codelabs/setup-qsti-qemu-on-ubuntu/index.html | QEMU setup walkthrough | Follow actual installed version |
| https://qnx.com/developers/docs/8.0/com.qnx.doc.neutrino.sys_arch/topic/ipc_Sync_messaging.html | QNX native request/reply IPC | Verify blocking and timeouts |
| https://qnx.com/developers/docs/8.0/com.qnx.doc.neutrino.lib_ref/topic/t/timertimeout.html | Kernel blocking timeout | Not a universal deadline guarantee |
| https://www.qnx.com/developers/docs/8.0/com.qnx.doc.qnxsdp.migration/topic/kernel.html | QNX 8 clocks/tracing behavior | Verify target privileges and trace support |
| https://mujoco.readthedocs.io/en/stable/computation/ | Actuators, contact and dynamics | Model validity must be demonstrated |
| https://mujoco.readthedocs.io/en/latest/APIreference/APIfunctions.html | Contact force API | Transform contact frame and sign correctly |
| https://pubmed.ncbi.nlm.nih.gov/40644075/ | Bilateral sensing prior art | Abstract only; not clinical outcome evidence |

Additional implementation sources: [dm_control Walker](https://github.com/google-deepmind/dm_control/blob/main/dm_control/suite/walker.xml), [Gymnasium Walker2D](https://github.com/Farama-Foundation/Gymnasium/blob/main/gymnasium/envs/mujoco/assets/walker2d.xml), [QNX 8 channel flags](https://qnx.com/developers/docs/8.0/com.qnx.doc.neutrino.lib_ref/topic/c/channelcreate.html), [QNX host installation](https://www.qnx.com/developers/docs/8.0/com.qnx.doc.qnxsdp.quickstart/topic/install_host.html), [QNX target release notes](https://qnx.com/developers/docs/qnxeverywhere/rel_notes.html). Verify asset-specific licenses and pinned revision; an upstream planar model is not a validated human gait model. Normal GRF and resultant GRF are distinct; resultant is magnitude of summed force vector, not sum of magnitudes.

## Research tasks before G1
1. Read relevant full-text papers where legally accessible; record methods, population, limitations and difference from our model.
2. Identify at least two credible prosthesis controller baselines and representative gait phases; document why implemented reduced-order analogues are fair (not commercial-device replicas).
3. Verify candidate model asset licenses and biomechanical assumptions; record masses, dimensions, constraints and sources.
4. Search public patents using bilateral/contralateral prosthetic control, load limit and balance terms. Record search scope, relevant claims and uncertainties. Do not make freedom-to-operate statements.
5. If a clinician or biomedical engineer reviews the concept voluntarily, record role, date and non-identifying feedback only with permission; absence of review is explicitly stated. Never upload health information to this repo.
