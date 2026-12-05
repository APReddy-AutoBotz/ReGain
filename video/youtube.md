# ReGain: testing what a prosthetic leg's software failure does to the body (QNX 8)

What happens to the other leg when a virtual ankle loses its controller? ReGain runs a separate native QNX process for each ankle. Watch the left controller stop while the independent supervisor keeps approving commands for the right ankle. The recorded comparison shows how that failure changed the right foot's peak load. The closing research preview shows what happened when a fixed brake slipped in an above-knee host simulation.

Simulation only. No device was worn.

Narration partly generated with ElevenLabs from the creator's own voice.

[Replay the measured results](https://apreddy-autobotz.github.io/ReGain/) · [Source code and evidence](https://github.com/APReddy-AutoBotz/ReGain)

## Chapters

Draft times assume an 18-second opening. Replace them with the first frame of each section after the original opening and final audio are locked.

- 00:00 Why I built ReGain
- 00:18 Falls, weight shifts and software
- 00:48 The simulation question
- 00:58 Live QNX experiment
- 01:22 The other foot after the failure
- 01:38 Lower peak, more support
- 01:57 Inside the supervisor
- 02:11 Above-knee host research
- 02:29 Simulation only

## Sources

- Miller, Speechley and Deathe surveyed people with lower-extremity amputations about falls in the preceding year. [Archives of Physical Medicine and Rehabilitation, 2001](https://pubmed.ncbi.nlm.nih.gov/11494181/)
- Anderson and colleagues examined falls during transfers after dysvascular transtibial amputation. [PM&R, 2021](https://pubmed.ncbi.nlm.nih.gov/32249517/)
- Campbell, Stevens and Wurdeman compared injurious falls across four microprocessor knee groups and a published benchmark. [Journal of Rehabilitation and Assistive Technologies Engineering, 2020](https://doi.org/10.1177/2055668320968476)
- The FDA recorded a Class 2 recall for firmware that could shut down a prosthetic knee. [Recall Z-1789-2024](https://www.accessdata.fda.gov/scripts/cdrh/cfdocs/cfres/res.cfm?id=206949)
- The matched native ankle trials and the fixed-brake host feasibility report contain the simulation measurements. [Matched QNX results](https://github.com/APReddy-AutoBotz/ReGain/blob/main/evidence/v2/20261201-stage-d/matched-results.md) · [Host feasibility report](https://github.com/APReddy-AutoBotz/ReGain/blob/main/evidence/above-knee/20261205-feasibility/report.md)
