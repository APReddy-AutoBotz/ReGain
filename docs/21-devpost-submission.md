# ReGain Research Studio

## Inspiration

In the focus groups behind the Prosthetic Limb Users Survey of Mobility, people described limiting their movement when a prosthesis behaved unpredictably. A separate study asked prosthetic foot users about their daily activities. Of the 11 users who completed its questionnaire, 36% reported a fall in the preceding six months and 45% said the possibility of falling had changed which activities they joined. These figures describe that small group. Participants in a study of transfemoral prostheses and knee disarticulation also described sudden failures that interrupted their mobility. Their accounts prompted our engineering question. If one ankle’s controller fails, what changes under the other foot? [PLUS-M focus groups](https://pmc.ncbi.nlm.nih.gov/articles/PMC4635102/) · [Prosthetic-foot study](https://doi.org/10.1097/JPO.0000000000000102) · [Transfemoral prosthesis study and focus groups](https://doi.org/10.1371/journal.pone.0276874)

## What it does

ReGain lets a prosthetics engineer compare controllers during the same supported weight transfer. In the two-ankle simulation, the engineer can stop the left policy process and watch the supervisor reduce the left command to zero while the right policy continues to receive approvals. In the recorded example, the right foot’s peak resultant force increased from **234.8 N to 269.8 N (+35.0 N)**. The replay puts both runs on one clock and links the traces to their source files. It opens in a browser without a QNX installation. [Explore the recorded comparison](https://apreddy-autobotz.github.io/ReGain/compare.html) · [Original fault measurements](https://github.com/APReddy-AutoBotz/ReGain/blob/2b929910f77bd0351a27d281cc94f5b017d23eeb/evidence/v2/20261201-stage-d/faults/physical-outcomes.md)

## How we built it

MuJoCo computes the foot contact forces on the host. Inside a QEMU guest running QNX 8.0.0, each ankle policy proposes a command. An independent supervisor identifies the sending process, checks the proposal, and decides what can be applied. The host advances the model only after checking the supervisor’s reply. Disconnect pulses and native message timeouts give the supervisor a way to act when a policy stops answering. Each leg’s state is recorded alongside what happened in the model. [Native supervisor](https://github.com/APReddy-AutoBotz/ReGain/blob/2b929910f77bd0351a27d281cc94f5b017d23eeb/controller/qnx/two_service.cpp) · [Host approval gate](https://github.com/APReddy-AutoBotz/ReGain/blob/2b929910f77bd0351a27d281cc94f5b017d23eeb/protocol/host_gate.py) · [Reproduced guest build and browser runs](https://github.com/APReddy-AutoBotz/ReGain/blob/2b929910f77bd0351a27d281cc94f5b017d23eeb/evidence/v2/20261201-stage-e/report.md)

## Challenges

It was easy to lower the peak force under one foot by asking more of the spring supporting the body. We fixed the support criteria before comparing controllers and scored the feet and spring together. Timing required a second distinction. The guest-service 99th percentile was 0.867 ms under lower-priority CPU load. The full loop missed its 10 ms timing requirement under every tested load condition. [Comparison protocol](https://github.com/APReddy-AutoBotz/ReGain/blob/2b929910f77bd0351a27d281cc94f5b017d23eeb/experiments/v2-matched-protocol.md) · [Timing results](https://github.com/APReddy-AutoBotz/ReGain/blob/2b929910f77bd0351a27d281cc94f5b017d23eeb/evidence/p1-1/20261201-preemption/paced-01/report.md)

## Accomplishments

All 80 native two-prosthesis transfers completed. The coordinated controller reduced the initially loaded foot’s peak resultant force by 23.5–23.9 N against two comparison controllers. Horizontal support increased on the root-mean-square measure, so all 40 combined comparisons failed. An engineer can inspect each comparison and replay the native decisions against the model. [Force and support results](https://github.com/APReddy-AutoBotz/ReGain/blob/2b929910f77bd0351a27d281cc94f5b017d23eeb/evidence/v2/20261201-stage-d/matched-results.md) · [Independent physics replay](https://github.com/APReddy-AutoBotz/ReGain/blob/2b929910f77bd0351a27d281cc94f5b017d23eeb/evidence/v2/20261201-stage-d/matched/reintegration.json)

## What we learned

A right ankle can keep receiving valid commands while the load under the right foot rises. Process isolation and force measurements answer different questions. An engineer deciding whether to take a revision to the bench needs both. Our evidence covers a supported planar simulation with prescribed hip and knee motion. Human comfort, walking confidence and fall outcomes require separate research. [Measured effects of policy loss](https://github.com/APReddy-AutoBotz/ReGain/blob/2b929910f77bd0351a27d281cc94f5b017d23eeb/evidence/v2/20261201-stage-d/faults/physical-outcomes.md) · [Model limits](https://github.com/APReddy-AutoBotz/ReGain/blob/2b929910f77bd0351a27d281cc94f5b017d23eeb/docs/19-two-prosthesis-preview.md#scope-of-the-measurements)

## What's next

We want an outside lab to reproduce a failure in its own controller, then compare that result on an unworn open-source powered leg on a test bench. We also want people who use one or two lower-limb prostheses, and prosthetists, to tell us about the last time a device behaved unexpectedly and which response they would have wanted. Their priorities should help determine the next test case.

## Built with

QNX SDP 8.0.0, QNX Neutrino native IPC, QEMU/KVM, C++, C, Python, MuJoCo, NumPy, HTML, CSS and JavaScript. The licensed QNX tools build the controllers. The public repository includes the source, instructions and measured evidence. [QNX target and toolchain](https://github.com/APReddy-AutoBotz/ReGain/blob/2b929910f77bd0351a27d281cc94f5b017d23eeb/docs/qnx8-api-ref.md) · [Model provenance](https://github.com/APReddy-AutoBotz/ReGain/blob/2b929910f77bd0351a27d281cc94f5b017d23eeb/docs/model-provenance.md) · [Project and build instructions](https://github.com/APReddy-AutoBotz/ReGain/blob/2b929910f77bd0351a27d281cc94f5b017d23eeb/README.md)
