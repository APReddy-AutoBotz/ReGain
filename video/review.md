# Demo review · 5 December 2026

**Full-cut gate PASS.** The local owner-review MP4 runs 2:36.200. All nine sections use the creator’s saved ElevenLabs voice. The source branch is `codex/video`, based on merged PR #25 at `02236d9`. The fixed-brake host feasibility result remains NO-GO.

| Check | Result | Measurement or evidence |
| --- | --- | --- |
| Landing copy and regressions | PASS | T30/T31 passed four tests. T31 offline keyboard, print and mobile checks passed. T35 passed all 36 visibility cases, with 52.76 fps measured on this host. Landing and replay console messages numbered zero. Landing plus media totalled 6,128,672 bytes. |
| Claims and voice | PASS | All 18 ledger entries are verified. The personal opening is the creator’s own account and photo. The owner chose the same saved voice for all nine sections. Each block matched its independent transcription. Total TTS generation used 2,224 of 3,000 authorised credits. [Claim ledger](claims.csv) · [Voice and hashes](voice.md) |
| Genuine live footage | PASS | Three separate complete paired QNX runs and three local exports. Take 06 shows the left ankle degraded at interval 163 and at zero by 166. All 260 right-ankle decisions were approved. The edit is one continuous 24-second selection at 1×. [Six attempted takes](takes/log.md) |
| Replay and host scenes | PASS | Seven deterministic 1080p30 source clips, with zero console messages. Native and host source hashes, frame indices and still hashes are recorded. The diagnostics scene uses the labelled archived device read. [Source receipts](recorded-shots.json) |
| Full-cut picture and sound | PASS | 156.200 s, H.264 High, yuv420p, 1920×1080 at 30 fps. Stereo AAC at 48 kHz, encoded at a 192 kb/s target and averaging 181.5 kb/s. Integrated loudness −14.1 LUFS. True peak −1.1 dBTP. The research cards run 5.3 to 9.3 seconds each. |
| Full-cut images and OCR | PASS | Inspected the 41-cell contact sheet and OCR from 71 full-size frames, including every fifth second. Both faces are cropped from the personal photo. Both OCR flags matched previously reviewed, pixel-identical images of numeric horizontal-support readings. Zero unresolved flags. [OCR review](ocr-review.json) · [Output hashes](output-hashes.json) |
| Final mix and English captions | PASS | 52 timed cues. All nine source waveforms aligned to the final AAC at zero measured offset. Across 528 voiced quarter-second windows, the minimum correlation was 0.94282. The unprompted mix transcription had nine differences after normalization. Independent block transcripts, the numerical text and targeted second readings resolved all nine. [Caption file](captions.en.srt) · [ASR differences and decisions](final-audio-review.json) |

## Commands and exits

From the repository root, the step-0 checks were `python -B -m unittest -v studio.test_recorded_replay`, `node scripts/check-replay-browser.cjs`, `node scripts/check-rehab-browser.cjs` and `node scripts/check-knee-preview.cjs`, all exit 0. Local browser receipts are under `runs/video-step0-*`.

`node video/capture-recorded.cjs`, `python -B video/audit-takes.py take-06 --in-frame 132 --frames 720`, `python -B video/build.py --scenes research question live failure tradeoff diagnostics knee end`, `python -B video/build.py --check-body` and `python -B video/verify.py --check-body` exited 0. The last two commands check the body only. Both JavaScript capture files passed `node --check` and the production Python files parsed successfully.

The first full render inherited the full-range JPEG colour tag. The build now converts the opening to limited-range yuv420p. `python -B video/build.py` then exited 0. `python -B video/align-audio.py` and `python -B video/verify.py video/out/aligned-words.json --asr-srt video/out/final-unprompted.srt` exited 0. Unprompted Whisper small.en read the entire decoded mix. A second model checked the technical words in the live, failure, knee and closing sections. The PCM used for transcription had the same SHA-256 as the decoded delivered MP4.

The local hand-off is `video/out/regain-demo.mp4`, `video/out/contact-sheet.png` and `video/captions.en.srt`. The media and the original personal photo stay outside Git. The [publication draft](youtube.md) includes the final chapters and full narration disclosure. Owner review and publication remain pending.
