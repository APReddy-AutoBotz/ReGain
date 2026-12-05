# Narration

The owner selected their existing clone in this chat on December 5, 2026: “I have my own clone voice in Elevenlabs and it is connected with you, the voice name is "APReddy"”. The connected workspace lists **Ap Reddy**, voice ID `JjU2qkQtVPvw5W0Ljiov`. This production used that existing voice. The owner subsequently asked to use this same clone throughout the demo, including the personal opening. All nine blocks use the saved voice.

The owner authorised up to **3,000 existing credits**. Nine single-variation generations used **2,224 TTS credits**. The opening cost 243 credits. Each word-timed transcription was estimated at 0 credits. The connector supplied no separate final transcription price. No retries were required.

Model `eleven_v4`; independent recognizer `eleven_scribe_v1`. Stability, similarity and style were provider defaults: the speech connector exposes no numeric controls or effective values for these settings. Pronunciation used Q-N-X and numbers written out in full. [Exact synthesis inputs, independent transcripts, timings and generation IDs](narration-check.json)

| Block | Seconds (ffprobe) | Local MP3 SHA-256 |
| --- | ---: | --- |
| opening | 15.600000 | `8f326b5604b51edb292333b3da9f1844ebe12b234ac95d9eca74bebdce9948fe` |
| research | 28.960000 | `22f17b877b8447f4bb1bb075bcf8eb9eb00169ce57b7af1f4a0a2d46542abbe5` |
| question | 9.600000 | `f73fccea137e81eb2001b47e458163fb9e1bc289c08b628352d0eb8d5eecce61` |
| live | 23.920000 | `5425f559d16283121cf9136ad5a0f764c8a5d607f0c7e8a75505812c31a7ab74` |
| failure | 13.920000 | `a9b3b693ece11e88198a9bc9f99a133e044eab0411dc172b5fe72506ee3de336` |
| tradeoff | 16.640000 | `d89b272c536c73f1cf3bec8f9c1fa9996429499577664c0105c81c0aeb96dc0e` |
| diagnostics | 13.280000 | `b47c2dc5b076eeeba009f661632f465dab753b55baa1fabd669c0c7142ffcc19` |
| knee | 16.960000 | `29c1f6b417dd2356827aa9e7d045b407aaf4fad278733665f537b4608303fa69` |
| end | 8.320000 | `814edfb6b5698da4c25e8cf22ee1d9f3062cdb6cd715f4f110657ba7a09067f9` |

## Synthesis inputs

**opening**

I wear an above-knee prosthesis on my left leg, and my right leg is injured too. Right now I walk with a walker. Every time I shift my weight, I'm trusting my prosthesis, and trusting that my other leg can take whatever the prosthesis doesn't.

**research**

I'm not alone. In one survey, more than half of people with lower-limb amputations reported a fall in the past year. In another study, the most frequent falls came from shifting weight during everyday transfers. Two software-controlled knee models were linked to fewer injurious falls than a published comparison group. That makes software part of the leg. In twenty twenty-four, a prosthetic knee was recalled because its firmware could shut it down.

**question**

So I built ReGain to answer one question before any update reaches someone's leg: if the software fails, what happens to the rest of the body?

**live**

Here it is running live on Q-N-X eight. Each prosthetic ankle's controller is its own process, and an independent supervisor checks every command before the simulation applies it. Now I kill the left controller. Q-N-X tells the supervisor the process is gone, and the supervisor ramps that ankle to zero on its own authority. The right controller keeps getting approvals.

**failure**

Here is the same failure from a recorded Q-N-X run, matched against a normal run from an identical start. The right foot's peak load rises by thirty-five newtons, about twelve and a half percent of model body weight.

**tradeoff**

ReGain also catches quieter costs. This coordinated controller lowered the peak on the loaded foot by about twenty-four newtons, but the body needed slightly more support. Under the rule we fixed in advance, that is a fail, and ReGain reports it.

**diagnostics**

Underneath: a separate process per ankle, Q-N-X message passing, kernel-delivered disconnect notices, and a status device showing the left ankle degraded while the right stays active.

**knee**

Then I tried my own amputation level. In a host simulation, when the knee controller failed under load, the knee folded about forty degrees more than the active knee. A simple brake slipped. A stronger one held, but the body leaned harder on its support.

**end**

ReGain starts with the ankle. The knee is next. A controller's first failure should happen here, not on someone's leg.
