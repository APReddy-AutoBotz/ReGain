"""Verify the final audio, make timed captions, inspect every shot and run frame OCR."""
import argparse
import csv
import difflib
import json
import math
import re
import textwrap
from pathlib import Path

from build import FPS, OUT, VIDEO, digest, ff, run, stamp


def normalize(words):
    text = words.casefold().replace("’", "'")
    for pattern, value in [(r"\bq[ .\-]?n[ .\-]?x\b", "qnx"), (r"\b2024\b","twenty twenty four"),
                           (r"\b35\b","thirty five"), (r"\b24\b","twenty four"), (r"\b40\b","forty"),
                           (r"\b8\b","eight")]:
        text = re.sub(pattern, value, text)
    return re.findall(r"[a-z0-9']+",text)


def captions(words):
    cues,chunk=[],[]
    def flush():
        if chunk:
            text=" ".join(w["text"] for w in chunk)
            lines=textwrap.wrap(text,42)
            if len(lines)==2:
                parts=text.split()
                splits=[(" ".join(parts[:i])," ".join(parts[i:])) for i in range(1,len(parts))]
                fits=[pair for pair in splits if max(map(len,pair))<=42]
                def break_cost(pair):
                    continuation=pair[1].lower().startswith(("on ","and ","but ","from ","when ","before ","in "))
                    return abs(len(pair[0])-len(pair[1])) - 14*continuation
                if fits: lines=min(fits,key=break_cost)
            cues.append(f"{len(cues)+1}\n{stamp(chunk[0]['start'])} --> {stamp(chunk[-1]['end'])}\n"+
                        "\n".join(lines)+"\n")
            chunk.clear()
    for w in words:
        if chunk and (w["end"]-chunk[0]["start"]>4.4 or
                      len(" ".join(x["text"] for x in [*chunk,w]))>78):
            flush()
        chunk.append(w)
        if w["text"].endswith((".","?","!")) or (
                w["text"].endswith(",") and len(chunk) >= 4 and w["end"]-chunk[0]["start"] >= 1.2):
            flush()
    flush()
    return "\n".join(cues)


def time_claims(words, claims):
    tokens, times = [], []
    for word in words:
        pieces = normalize(word["text"])
        tokens.extend(pieces)
        times.extend([word["start"]] * len(pieces))
    for claim in claims:
        phrase = normalize(claim["exact_words"])
        matches = [i for i in range(len(tokens) - len(phrase) + 1)
                   if tokens[i:i + len(phrase)] == phrase]
        if len(matches) != 1:
            raise ValueError(f"{claim['id']}: expected one spoken match, found {len(matches)}")
        at = round(times[matches[0]] * 1000)
        minutes, millis = divmod(at, 60_000)
        claim["time_code"] = f"{minutes:02}:{millis / 1000:06.3f}"


def match_final(transcript, claims):
    observed=json.loads(transcript.read_bytes())
    script=(VIDEO/"script.md").read_text(encoding="utf-8")
    expected=" ".join(re.findall(r"^> (.+)$",script,re.M))
    words=[w for w in observed["words"] if w.get("type","word")=="word"]
    assert normalize(" ".join(w["text"] for w in words))==normalize(expected),"Final audio word mismatch"
    assert all(w["end"]>=w["start"] for w in words)
    assert all(a["start"]<=b["start"] for a,b in zip(words,words[1:]))
    (VIDEO/"captions.en.srt").write_text(captions(words),encoding="utf-8")
    if any(r["verified"]!="yes" for r in claims):
        raise ValueError("Unverified claim still present")
    time_claims(words, claims)


def check_mix_readback(transcript, srt, review):
    """Require a complete independent reading and review any disagreement with the timed captions."""
    audio = json.loads(transcript.read_bytes())
    assert audio["movie_sha256"] == digest(OUT / "regain-demo.mp4")
    expected = normalize(" ".join(w["text"] for w in audio["words"]))
    lines = srt.read_text(encoding="utf-8-sig").splitlines()
    actual = normalize(" ".join(s for s in lines if s.strip() and not s.strip().isdigit() and "-->" not in s))
    matcher = difflib.SequenceMatcher(a=expected, b=actual, autojunk=False)
    differences = [{"at_expected_word":i, "caption":" ".join(expected[i:j]), "recognized":" ".join(actual[k:l])}
                   for kind,i,j,k,l in matcher.get_opcodes() if kind != "equal"]
    result = {"raw_asr_sha256":digest(srt), "movie_sha256":audio["movie_sha256"],
              "expected_words":len(expected), "recognized_words":len(actual), "differences":differences}
    (OUT/"final-asr-diff.json").write_text(json.dumps(result, indent=2), encoding="utf-8")
    if differences:
        reviewed = json.loads(review.read_bytes())
        if any(reviewed.get(k) != v for k,v in result.items()) or not reviewed.get("review"):
            raise ValueError("The final-mix ASR differences require review against the measured source audio")


def inspect_pictures(movie, check, timeline, claims, *, prefix=""):
    duration=float(check["probe"]["streams"][0]["duration"])
    samples={r["frame"]+min(15,r["frames"]-1) for r in timeline}
    for row in claims:
        minutes,seconds=row["time_code"].split(":")
        samples.add(round((60*int(minutes)+float(seconds))*FPS))
    if max(samples)>=duration*FPS: raise ValueError("Claim time outside final cut")
    frames=OUT/("inspection-"+check["sha256"][:16]);frames.mkdir(exist_ok=True)
    times=sorted(samples|set(range(0,math.floor(duration*FPS),5*FPS)))
    for frame in times:
        ff("-v","error","-ss",frame/FPS,"-i",movie,"-frames:v",1,frames/f"frame-{frame:05}.png")
    sheet=OUT/(prefix+"contact-sheet.png")
    # One cell per distinct shot/claim frame; every 5 s is OCR'd separately at full resolution.
    order=frames/"sheet.ffconcat"
    order.write_text("\n".join(f"file 'frame-{f:05}.png'" for f in sorted(samples))+"\n",encoding="ascii")
    ff("-v","error","-f","concat","-safe","0","-i",order,"-vf",
       f"scale=480:270,tile=3x{math.ceil(len(samples)/3)}:padding=3:margin=3",
       "-frames:v",1,sheet)
    # The native OCR engine has a maximum image dimension; inspect each full-resolution cell too.
    sheet_small=frames/"contact-sheet.png"
    ff("-v","error","-i",sheet,"-vf","scale=w='min(1800,iw)':h='min(1800,ih)':force_original_aspect_ratio=decrease",
       "-frames:v",1,sheet_small)
    ocr=json.loads(run(["powershell.exe","-NoProfile","-File","ocr.ps1",frames]))
    flags=screen_flags(ocr)
    reviewed=json.loads((VIDEO/"ocr-review.json").read_bytes())
    unresolved={k:v for k,v in flags.items() if reviewed.get(digest(frames/k),{}).get("tokens")!=v}
    (OUT/(prefix+"ocr.json")).write_text(json.dumps({"frames":ocr,"flags":flags,"unresolved":unresolved},indent=2))
    print(f"{len(times)} full-size images, {len(samples)} contact-sheet cells, {len(flags)} flagged, {len(unresolved)} unresolved.")
    if unresolved: raise ValueError("Inspect flagged frames before approval")
    artifacts=[movie,sheet,OUT/(prefix+"technical-check.json"),OUT/(prefix+"ocr.json"),
               *frames.glob("*.png"),*(OUT/"audio").glob("*.mp3"),*(OUT/"shots").glob("*.mp4"),
               *(OUT/"shots").glob("*.png")]
    for scene in json.loads((VIDEO/"edl.json").read_bytes())["scenes"]:
        if prefix and scene["id"]=="opening": continue
        artifacts.append(OUT/"edit"/(scene["id"]+"-section.mkv"))
        for i in range(len(scene["shots"])):
            artifacts.append(OUT/"edit"/f"{scene['id']}-{i}.mp4")
    if not prefix:
        artifacts.extend([VIDEO/"captions.en.srt",OUT/"owner/opening.jpg",
                          OUT/"aligned-words.json",OUT/"final-asr-diff.json"])
    hashes={p.relative_to(VIDEO).as_posix():digest(p) for p in sorted(artifacts)}
    (VIDEO/(prefix+"output-hashes.json")).write_text(json.dumps(hashes,indent=2)+"\n",encoding="utf-8")


def screen_flags(ocr):
    allowed=(r"(?:https?://)?(?:github\.com/APReddy-AutoBotz/ReGain|"
             r"apreddy-autobotz\.github\.io/ReGain)/?(?![\w/?#-])")
    suspicious=(r"\b(?:https?|ftp)://\S+|\b(?:[a-z0-9-]+\.)+[a-z]{2,24}\b|"
                r"\b(?:\d{1,3}\.){3}\d{1,3}\b|[A-Z]:[\\/]\S+|\\\\[\w.-]+\\\S+|"
                r"(?:^|\s)/(?:Users|home|mnt|tmp|var|etc)/\S+|"
                r"\b(?:codex|chatgpt|claude|microsoft|google|ossur|rheo|ottobock|qnxuser|localhost)\b")
    flags={}
    for name,body in ocr.items():
        found=re.findall(suspicious,re.sub(allowed,"",body,flags=re.I),re.I)
        if found: flags[name]=found
    return flags


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("transcript",type=Path,nargs="?",help="Independent final-mix STT with word start/end seconds")
    parser.add_argument("--asr-srt",type=Path,help="Unprompted transcription of the decoded final mix")
    parser.add_argument("--check-body",action="store_true",help="Inspect the narrator sections before the opening is available")
    args=parser.parse_args()
    if bool(args.transcript) == args.check_body:
        parser.error("Supply either the final transcript or --check-body")
    prefix="body-" if args.check_body else ""
    movie=OUT/("body-check.mp4" if args.check_body else "regain-demo.mp4")
    check=json.loads((OUT/(prefix+"technical-check.json")).read_bytes())
    assert digest(movie)==check["sha256"]
    claims=list(csv.DictReader((VIDEO/"claims.csv").read_text(encoding="utf-8").splitlines()))
    if args.check_body:
        edl=json.loads((VIDEO/"edl.json").read_bytes())
        narration=json.loads((VIDEO/"narration-check.json").read_bytes())["blocks"]
        timeline, words, current=[],[],0
        for scene in edl["scenes"]:
            if scene["id"]=="opening": continue
            words.extend({"start":current/FPS+t,"text":word} for t,_,word in narration[scene["id"]]["words"])
            for shot in scene["shots"]:
                frames=round((shot["out"]-shot["in"])*FPS)
                timeline.append({"frame":current,"frames":frames})
                current+=frames
        claims=[c for c in claims if c["id"]!="O1"]
        time_claims(words,claims)
        inspect_pictures(movie,check,timeline,claims,prefix=prefix)
        return
    if args.asr_srt is None:
        parser.error("Supply --asr-srt from the decoded final audio for full-cut verification")
    check_mix_readback(args.transcript,args.asr_srt,VIDEO/"final-audio-review.json")
    match_final(args.transcript,claims)
    timeline=json.loads((OUT/"timeline.json").read_bytes())
    inspect_pictures(movie,check,timeline,claims)
    with (VIDEO/"claims.csv").open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(claims[0]), quoting=csv.QUOTE_ALL, lineterminator="\n")
        writer.writeheader()
        writer.writerows(claims)


if __name__=="__main__":
    main()
