"""Build local sections or the final film from the edit decision list and original recordings."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess

VIDEO = Path(__file__).resolve().parent
ROOT = VIDEO.parent
OUT = VIDEO / "out"
FPS = 30


def run(args, *, log=False):
    p = subprocess.run(list(map(str, args)), cwd=VIDEO, capture_output=True, text=True, encoding="utf-8", errors="replace")
    if p.returncode:
        raise RuntimeError(p.stderr[-2500:])
    return p.stderr if log else p.stdout


def ff(*args, log=False):
    return run(["ffmpeg", "-hide_banner", "-nostdin", "-y", *args], log=log)


def probe(file):
    return json.loads(run(["ffprobe", "-v", "error", "-show_streams", "-show_format", "-of", "json", file]))


def digest(file):
    return hashlib.sha256(file.read_bytes()).hexdigest()


def stamp(seconds, ass=False):
    unit = 100 if ass else 1000
    whole, frac = divmod(round(seconds*unit), unit)
    h, rem = divmod(whole, 3600)
    m, s = divmod(rem, 60)
    return f"{h:d}:{m:02}:{s:02}.{frac:02}" if ass else f"{h:02}:{m:02}:{s:02},{frac:03}"


def panel_content(name, caption):
    if name == "card":
        return caption.rsplit("\n", 1)
    if name == "trace":
        text = (ROOT / "evidence/sprint/20261203-pair-console/trace-excerpt.txt").read_text()
        return ["Kernel trace · native two-policy trial", "\n".join(re.findall(r'STR:"([^"]+)"', text))]
    if name == "device":
        rows = json.loads((ROOT / "evidence/sprint/20261203-pair-console/native/device-reads.json").read_bytes())
        return ["Recorded QNX device read", "\n".join(
            f"seq={r['fields']['seq']}    left_state={r['fields']['left_state']}    right_state={r['fields']['right_state']}"
            for r in rows)]
    if name == "methods":
        readme = (ROOT / "README.md").read_text(encoding="utf-8")
        section = readme.split("## How ReGain uses QNX", 1)[1].split("\n## ", 1)[0]
        entries = [l.split("|")[1].strip() for l in section.splitlines() if l.startswith("| ")]
        features = [v for v in entries if v in {"Channels, native messages and disconnect pulses",
                                                "Process isolation", "Read-only resource manager"}]
        if len(features) != 3:
            raise ValueError("The README feature table changed")
        return ["How ReGain uses QNX", "\n".join(features)]
    return None


def write_overlay(file, label, caption, duration, panel):
    header = """[Script Info]
ScriptType: v4.00+
PlayResX: 1920
PlayResY: 1080
WrapStyle: 0
[V4+ Styles]
Format: Name,Fontname,Fontsize,PrimaryColour,SecondaryColour,OutlineColour,BackColour,Bold,Italic,Underline,StrikeOut,ScaleX,ScaleY,Spacing,Angle,BorderStyle,Outline,Shadow,Alignment,MarginL,MarginR,MarginV,Encoding
Style: Label,Segoe UI,35,&H00FFFFFF,&H00FFFFFF,&H00253C32,&H00253C32,0,0,0,0,100,100,0,0,3,9,0,7,48,48,34,1
Style: Card,Segoe UI,78,&H00E8F4ED,&H00FFFFFF,&H00000000,&H00000000,-1,0,0,0,100,100,0,0,1,0,0,4,120,120,0,1
Style: Citation,Segoe UI,40,&H00C8DECA,&H00FFFFFF,&H00000000,&H00000000,0,0,0,0,100,100,0,0,1,0,0,4,120,100,0,1
Style: Cue,Segoe UI,39,&H00FFFFFF,&H00FFFFFF,&H00253C32,&H00253C32,0,0,0,0,100,100,0,0,3,8,0,1,52,60,100,1
[Events]
Format: Layer,Start,End,Style,Name,MarginL,MarginR,MarginV,Effect,Text
"""
    lines = []
    def add(style, text, position=""):
        if text:
            safe = text.replace("{", "").replace("}", "").replace("\n", r"\N")
            lines.append(f"Dialogue: 0,0:00:00.00,{stamp(duration, True)},{style},,0,0,0,,{position}{safe}")
    placement={"LIVE · QNX 8.0 target":r"{\pos(1502,310)}",
               "Host simulation research preview · not run on QNX":r"{\pos(54,93)\fs30}"}
    add("Label", label, placement.get(label,""))
    if panel:
        add("Card", panel[0], r"{\pos(115,405)}")
        add("Citation", panel[1], r"{\pos(115,710)}")
    else:
        add("Cue", caption)
    file.write_text(header+"\n".join(lines)+"\n", encoding="utf-8")


def render_scene(scene):
    parts, timeline, frame_count = [], [], 0
    audio = VIDEO / scene["audio"] if scene["audio"] != "original" else None
    for i, shot in enumerate(scene["shots"]):
        s = dict(shot)
        if "photo_and_recording" in s and not (VIDEO/s["file"]).exists():
            pair=s["photo_and_recording"]
            if not all((VIDEO/pair[k]).is_file() for k in ("file","audio")):
                raise ValueError("Original owner opening required: opening.mp4 or opening.jpg and opening.wav in video/out/owner")
            s["file"],s["still"]=pair["file"],True
            audio=VIDEO/pair["audio"]
        if s.get("selection"):
            selected = json.loads((VIDEO/s["selection"]).read_bytes())
            take = VIDEO/selected["file"]
            if selected["sha256"] != digest(take) or selected["dropped_fraction"] >= .01:
                raise ValueError("Selected live take failed identity or frame-delivery check")
            if selected["complete_takes"] < 3 or digest(VIDEO/selected["export"]) != selected["export_sha256"]:
                raise ValueError("Missing live take comparison or export")
            if (s["file"], s["in"], s["out"]) != (selected["file"], selected["in"], selected["out"]):
                raise ValueError("EDL does not match the audited continuous live take")
            s.update(file=selected["file"], **{"in":selected["in"], "out":selected["out"]})
        name, caption = s["file"], s.get("caption","")
        panel = panel_content(name,caption)
        media = VIDEO/name
        if not panel and not media.is_file():
            raise FileNotFoundError(media)
        if not audio:
            audio = media
        end = s["out"] if s["out"] is not None else float(probe(audio)["format"]["duration"])
        frames = round((end-s["in"])*FPS)
        if frames <= 0:
            raise ValueError("Empty cut")
        duration = frames/FPS
        if s.get("original") and scene["id"] == "live":
            video = next(v for v in probe(media)["streams"] if v["codec_type"]=="video")
            if (video["width"],video["height"],video["r_frame_rate"]) != (1920,1080,"30/1"):
                raise ValueError("Live take must already be 1080p30")
        prefix=f"{scene['id']}-{i}"
        overlays=OUT/"edit"/(prefix+".ass")
        label=s.get("label",scene["label"])
        write_overlay(overlays,label,caption,duration,panel)
        if panel:
            inputs=["-f","lavfi","-i","color=c=0x173c34:s=1920x1080:r=30"]
        elif s.get("still"):
            inputs=["-loop","1","-framerate","30","-i",media]
        else:
            inputs=["-ss",str(s["in"]),"-i",media]
        filters=f"ass=out/edit/{prefix}.ass"
        if scene["id"]=="opening":
            filters="scale=1920:1080:force_original_aspect_ratio=decrease,pad=1920:1080:(ow-iw)/2:(oh-ih)/2,setsar=1,fps=30"
        part=OUT/"edit"/(prefix+".mp4")
        ff("-v","error",*inputs,"-frames:v",frames,"-an","-vf",filters,"-c:v","libx264","-preset","veryfast",
           "-threads","4","-profile:v","high","-crf","17","-pix_fmt","yuv420p",part)
        actual=probe(part)["streams"][0]
        if int(actual["nb_frames"])!=frames:
            raise ValueError(f"{prefix}: source ended early")
        parts.append(part)
        timeline.append({"scene":scene["id"],"shot":i,"frame":frame_count,"frames":frames,"label":label})
        frame_count+=frames
    duration=frame_count/FPS
    if float(probe(audio)["format"]["duration"])>duration+.04:
        raise ValueError("Narration longer than scene "+scene["id"])
    path_list=OUT/"edit"/(scene["id"]+".ffconcat")
    path_list.write_text("\n".join(f"file '{p.name}'" for p in parts)+"\n",encoding="ascii")
    section=OUT/"edit"/(scene["id"]+"-section.mkv")
    ff("-v","error","-f","concat","-safe","0","-i",path_list,"-i",audio,"-map","0:v","-map","1:a",
       "-c:v","copy","-af","aresample=48000,apad","-t",duration,"-ac","2","-c:a","pcm_s24le",section)
    return section,timeline,frame_count


def measurements(raw):
    return json.loads(re.findall(r'\{[^{}]*"input_i"[^{}]*\}', raw)[-1])


def assemble(sections, *, body_check=False):
    listing=OUT/"edit"/("body.ffconcat" if body_check else "master.ffconcat")
    listing.write_text("\n".join(f"file '{s.name}'" for s in sections)+"\n",encoding="ascii")
    source=["-f","concat","-safe","0","-i",listing]
    target="loudnorm=I=-14:LRA=9:TP=-1.2"
    measured=measurements(ff(*source,"-vn","-af",target+":print_format=json","-f","null",os.devnull,log=True))
    params=":".join(f"{name}={measured[source]}" for name,source in [
        ("measured_I","input_i"),("measured_LRA","input_lra"),("measured_TP","input_tp"),
        ("measured_thresh","input_thresh"),("offset","target_offset")])
    movie=OUT/("body-check.mp4" if body_check else "regain-demo.mp4")
    ff("-v","error",*source,"-map","0:v","-map","0:a","-c:v","copy","-af",target+":"+params+":linear=true",
       "-ar",48000,"-ac",2,"-c:a","aac","-b:a","192k","-movflags","+faststart",movie)
    check=probe(movie)
    loud=ff("-i",movie,"-vn","-af","ebur128=peak=true","-f","null",os.devnull,log=True).rsplit("Summary:",1)[-1]
    integrated=float(re.search(r"I:\s*([-\d.]+) LUFS",loud)[1])
    peak=float(re.search(r"Peak:\s*([-\d.]+) dBFS",loud)[1])
    video,audio=check["streams"]
    assert float(check["format"]["duration"])<175
    assert (video["codec_name"],video["profile"],video["width"],video["height"],video["pix_fmt"],video["r_frame_rate"])==(
        "h264","High",1920,1080,"yuv420p","30/1")
    assert audio["codec_name"]=="aac" and audio["sample_rate"]=="48000" and abs(int(audio["bit_rate"])-192000)<12000
    assert abs(integrated+14)<=1 and peak<=-1
    target = OUT/("body-technical-check.json" if body_check else "technical-check.json")
    target.write_text(json.dumps({"sha256":digest(movie),"probe":check,
        "integrated_lufs":integrated,"true_peak_dbtp":peak,"ebur128":loud},indent=2))


def main():
    ap=argparse.ArgumentParser(description=__doc__)
    group=ap.add_mutually_exclusive_group()
    group.add_argument("--scenes",nargs="+",help="Render only the specified sections for internal checks")
    group.add_argument("--check-body",action="store_true",help="Measure the eight locally rendered sections while the original opening is pending")
    args=ap.parse_args()
    edl=json.loads((VIDEO/"edl.json").read_bytes())
    (OUT/"edit").mkdir(exist_ok=True,parents=True)
    if args.check_body:
        sources=[OUT/"edit"/(s["id"]+"-section.mkv") for s in edl["scenes"] if s["id"]!="opening"]
        assemble(sources, body_check=True)
        return
    sections,shots,total=[],[],0
    for scene in edl["scenes"]:
        if args.scenes and scene["id"] not in args.scenes:
            continue
        output,rows,frames=render_scene(scene)
        for r in rows:
            r["frame"]+=total
        shots.extend(rows);sections.append(output);total+=frames
        print(scene["id"],frames,flush=True)
    if not args.scenes:
        if total>=175*FPS:
            raise ValueError("Edit exceeds the hard duration limit")
        assemble(sections)
        (OUT/"timeline.json").write_text(json.dumps(shots,indent=2))


if __name__=="__main__":
    main()
