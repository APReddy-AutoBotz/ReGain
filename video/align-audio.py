"""Check the nine transcribed sources against the decoded MP4 and place their word cues."""
import json
import subprocess

import numpy as np

from build import FPS, OUT, VIDEO, digest


RATE = 8000


def decode(path):
    pcm = subprocess.check_output(["ffmpeg", "-v", "error", "-i", str(path), "-map", "0:a:0",
                                   "-ac", "1", "-ar", str(RATE), "-f", "f32le", "-"])
    return np.frombuffer(pcm, dtype="<f4").astype(float)


def main():
    movie = OUT / "regain-demo.mp4"
    mix = decode(movie)
    narration = json.loads((VIDEO / "narration-check.json").read_bytes())["blocks"]
    scenes = json.loads((VIDEO / "edl.json").read_bytes())["scenes"]
    timeline = json.loads((OUT / "timeline.json").read_bytes())
    words, blocks = [], {}
    for scene in scenes:
        name = scene["id"]
        source = VIDEO / scene["audio"]
        pcm = decode(source)
        start = next(s["frame"] for s in timeline if s["scene"] == name) / FPS
        expected = round(start * RATE)
        # Use the loudest quarter-second to locate the source independently in the AAC stream.
        width = RATE // 4
        windows = pcm[:(len(pcm)//width)*width].reshape(-1, width)
        anchor = int(np.argmax(np.sum(windows**2, axis=1))) * width
        left = max(0, expected + anchor - RATE//12)
        right = min(len(mix), expected + anchor + width + RATE//12)
        correlations = np.correlate(mix[left:right], pcm[anchor:anchor+width], "valid")
        lag = left + int(np.argmax(correlations)) - anchor - expected
        assert abs(lag) <= RATE / FPS, (name, "audio offset exceeds one frame", lag)
        # Check all voiced windows, including the final word, against the original MP3.
        scores = []
        for pos in range(0, len(pcm), width):
            a = pcm[pos:pos+width]
            offset = expected + lag + pos
            if offset < 0:
                a, offset = a[-offset:], 0
            if len(a) < RATE//20 or np.sqrt(np.mean(a*a)) < .004:
                continue
            b = mix[offset:offset+len(a)]
            assert len(a) == len(b) and np.linalg.norm(b) > 0
            scores.append(float(np.dot(a,b)/(np.linalg.norm(a)*np.linalg.norm(b))))
        assert scores and min(scores) >= .93, (name, "source audio mismatch", min(scores, default=0))
        for t, end, word in narration[name]["words"]:
            end = min(end, len(pcm)/RATE)
            assert end >= t
            words.append({"text":word, "start":round(max(0,start+t+lag/RATE),4),
                          "end":round(start+end+lag/RATE,4), "type":"word"})
        blocks[name] = {"source_sha256":digest(source), "lag_ms":lag*1000/RATE,
                        "voiced_windows":len(scores), "minimum_correlation":round(min(scores),5)}
    receipt = {"movie_sha256":digest(movie), "method":"Scribe word cues aligned to decoded final AAC",
               "blocks":blocks, "words":words}
    (OUT/"aligned-words.json").write_text(json.dumps(receipt,ensure_ascii=False,indent=2),encoding="utf-8")
    print(json.dumps(blocks,indent=2))


if __name__ == "__main__":
    main()
