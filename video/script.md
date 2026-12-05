# ReGain demonstration script

The creator chose their saved ElevenLabs voice for all nine sections. Section times below indicate the first whole second containing each cut. The closed captions follow the word timings.

## 00:00 · opening

Owner-supplied photo 2, cropped below both faces, with the creator's cloned voice narrating their own account. The personal opening has no source label. Claim O1. To reproduce the still from the original 573×1280 JPEG, use the FFmpeg filter `crop=332:562:107:416:exact=1,setsar=1` with JPEG quality 2 and strip metadata. The prepared photo has SHA-256 `4ec879e49f04a42a3106605df0d032ff30c23aceba837f5cb05b429696f3764f`.

> I wear an above-knee prosthesis on my left leg, and my right leg is injured too. Right now I walk with a walker. Every time I shift my weight, I'm trusting my prosthesis, and trusting that my other leg can take whatever the prosthesis doesn't.

## 00:16 · research

The first 2.6 seconds show the measured rehab scene, Cinematic on and engineering overlay off, labelled **Recorded native QNX 8.0 run**. Four cards labelled **Published research** follow, each visible for at least five seconds. Claims R1, R2, R3, R4.

> I'm not alone. In one survey, more than half of people with lower-limb amputations reported a fall in the past year. In another study, the most frequent falls came from shifting weight during everyday transfers. Two software-controlled knee models were linked to fewer injurious falls than a published comparison group. That makes software part of the leg. In 2024, a prosthetic knee was recalled because its firmware could shut it down.

## 00:46 · question

Recorded rehab scene, Cinematic on and engineering overlay off. Source label: **Recorded native QNX 8.0 run**. Claims Q1.

> So I built ReGain to answer one question before any update reaches someone's leg: if the software fails, what happens to the rest of the body?

## 00:56 · live

One uninterrupted real guest and paired workbench take, three-quarter then feet. Source label: **LIVE · QNX 8.0 target**. Claims L1, L2, L3.

> Here it is running live on QNX 8. Each prosthetic ankle's controller is its own process, and an independent supervisor checks every command before the simulation applies it. Now I kill the left controller. QNX tells the supervisor the process is gone, and the supervisor ramps that ankle to zero on its own authority. The right controller keeps getting approvals.

## 01:20 · failure

Recorded left-fault comparison, feet at 41, then three-quarter at 260. Source label: **Recorded native QNX 8.0 run**. Claims F1, F2.

> Here is the same failure from a recorded QNX run, matched against a normal run from an identical start. The right foot's peak load rises by 35 newtons, about twelve and a half percent of model body weight.

## 01:36 · tradeoff

Lower peak, more support, Side camera. Source label: **Recorded native QNX 8.0 run**. Claims T1, T2.

> ReGain also catches quieter costs. This coordinated controller lowered the peak on the loaded foot by about 24 newtons, but the body needed slightly more support. Under the rule we fixed in advance, that is a fail, and ReGain reports it.

## 01:55 · diagnostics

README QNX methods, decoded trace, recorded device output. Source label: **Recorded native QNX 8.0 run**. Claims D1.

> Underneath: a separate process per ankle, QNX message passing, kernel-delivered disconnect notices, and a status device showing the left ankle degraded while the right stays active.

## 02:09 · knee

K2, K3 1.0×, then K3 1.5× at zero delay, Side camera. Source label: **Host simulation research preview · not run on QNX**. Claims K1, K2, K3.

> Then I tried my own amputation level. In a host simulation, when the knee controller failed under load, the knee folded about 40 degrees more than the active knee. A simple brake slipped. A stronger one held, but the body leaned harder on its support.

## 02:26 · end

Recorded rehab end card with repository and replay URLs and Simulation only. Source label: **Recorded native QNX 8.0 run**. Claims E1.

> ReGain starts with the ankle. The knee is next. A controller's first failure should happen here, not on someone's leg.

## Editorial decisions

The survey line names the study population and recall period. The knee study found a significant association for two models against a historical benchmark. The recorded peak comes from a scoring window, so the phrase “landing on the other leg at the moment the controller fails” was removed for source accuracy. The host knee number is additional flexion relative to K1. If the measured cut exceeds 2:50, remove “ReGain also catches quieter costs” next, then the weight-shift study line, and update the ledger, cards and audio. Preserve the owner's opening, live demonstration, labels and “Simulation only.”
