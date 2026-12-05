"""Cloud Studio V4: offline TTS, speech-aligned subtitles, licensed-media preview.
No publication, no paid API, no voice cloning. A human must review any preview.
"""
import argparse, json, math, re, subprocess, tempfile, unicodedata
from pathlib import Path
from difflib import SequenceMatcher
from media import commons, nasa, fetch_clip, candidates
ROOT=Path(__file__).resolve().parent
OUT=ROOT.parent/"output"/"v4"
def run(*args):
    subprocess.run([str(a) for a in args],check=True)
def probe(path):
    return json.loads(subprocess.check_output(["ffprobe","-v","error","-show_format","-show_streams","-of","json",str(path)],text=True))
def seconds(path):
    return float(probe(path)["format"]["duration"])
def stamp(sec):
    ms=max(0,round(sec*1000)); h,ms=divmod(ms,3600000); m,ms=divmod(ms,60000); s,ms=divmod(ms,1000)
    return f"{h:02}:{m:02}:{s:02},{ms:03}"
def normalized(text):
    return re.findall(r"\w+",unicodedata.normalize("NFC",text.lower()))
def make_captions(model,audio,expected,target):
    segments,_=model.transcribe(str(audio),language="vi",beam_size=3,word_timestamps=True,condition_on_previous_text=False)
    words=[w for seg in segments for w in (seg.words or []) if w.word.strip() and w.end>w.start]
    actual=" ".join(w.word.strip() for w in words)
    score=SequenceMatcher(None,normalized(expected),normalized(actual),autojunk=False).ratio()
    if score<.70: raise RuntimeError(f"Speech transcript mismatch ({score:.2f}); review narration")
    groups=[]; group=[]
    for w in words:
        if group and (len(group)>=6 or len(" ".join(x.word.strip() for x in group+[w]))>38 or w.end-group[0].start>3.2):
            groups.append(group); group=[]
        group.append(w)
    if group: groups.append(group)
    if not groups: raise RuntimeError("No subtitles")
    target.write_text("\n\n".join(f"{i}\n{stamp(g[0].start)} --> {stamp(g[-1].end)}\n"+" ".join(w.word.strip() for w in g) for i,g in enumerate(groups,1))+"\n",encoding="utf8")
    return round(score,3)
def tts_engine():
    from vieneu import Vieneu
    return Vieneu(backend="onnx",precision="fp32")
def asr_engine():
    from faster_whisper import WhisperModel
    return WhisperModel("small",device="cpu",compute_type="int8",cpu_threads=2)
def speak(tts,text,voice,out):
    tts.save(tts.infer(text,voice=voice),str(out))
    d=seconds(out)
    if not math.isfinite(d) or not .4<=d<=30: raise ValueError("Unexpected speech duration")
    return d
def catalogs(query):
    result={"commons":[],"NASA":[],"errors":[]}
    for name,fn in (("commons",commons),("NASA",nasa)):
        try: result[name]=fn(query)
        except Exception as e: result["errors"].append(name+": "+str(e))
    return result
def check_format(path,min_s,max_s,width,height):
    p=probe(path); vs=[x for x in p["streams"] if x["codec_type"]=="video"]; au=[x for x in p["streams"] if x["codec_type"]=="audio"]
    d=float(p["format"]["duration"])
    if len(vs)!=1 or len(au)!=1 or (vs[0]["width"],vs[0]["height"])!=(width,height) or vs[0]["codec_name"]!="h264" or au[0]["codec_name"]!="aac" or not min_s<=d<=max_s:
        raise RuntimeError("Output format rejected")
    return d
def smoke():
    # Real speech + ASR + FFmpeg. Test pattern is not publication material.
    with tempfile.TemporaryDirectory() as tmp:
        w=Path(tmp); phrase="Ánh sáng từ Mặt Trời cần hơn tám phút để tới Trái Đất."
        tts=tts_engine(); speak(tts,phrase,"Minh Đức",w/"voice.wav"); del tts
        model=asr_engine(); score=make_captions(model,w/"voice.wav",phrase,w/"captions.srt")
        run("ffmpeg","-v","error","-y","-f","lavfi","-i","testsrc2=size=360x640:rate=30","-i",w/"voice.wav","-vf",f"subtitles={w/'captions.srt'}","-shortest","-c:v","libx264","-pix_fmt","yuv420p","-c:a","aac",w/"smoke.mp4")
        d=check_format(w/"smoke.mp4",.4,30,360,640)
        print(json.dumps({"smoke":"PASS","duration":d,"transcript_similarity":score,"media":"TEST_PATTERN_NOT_FOR_PUBLICATION"},ensure_ascii=False))
        media=catalogs("Sun solar flare")
        print(json.dumps({"commons_candidates":len(media["commons"]),"nasa_candidates":len(media["NASA"]),"catalog_errors":media["errors"]},ensure_ascii=False))
        if not media["commons"] or not media["NASA"]: raise RuntimeError("One or both catalogs returned no candidates")
def preview():
    plan=json.loads((ROOT/"storyboard.json").read_text(encoding="utf8")); scenes=plan["scenes"]
    if not 6<=len(scenes)<=14 or sum(len(s["text"]) for s in scenes)>1800: raise ValueError("Storyboard outside preview limits")
    OUT.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory() as tmp:
        w=Path(tmp); tts=tts_engine(); durations=[]
        for i,s in enumerate(scenes): durations.append(speak(tts,s["text"],plan["voice"],w/f"voice{i}.wav"))
        del tts
        total=sum(durations); speed=max(.90,min(1.15,total/52))
        if not 45<=total/speed<=59.5: raise RuntimeError(f"Speech duration {total:.1f}s; revise storyboard")
        used=set(); credits=[]; discovery=[]; selected=[]
        # Resolve ALL usable footage before encoding any scene.
        for i,s in enumerate(scenes):
            sec=math.ceil(durations[i]/speed*30)/30
            raw=w/f"source{i}.media"
            attempts=0
            for item in candidates(s):
                if item["id"] in used: continue
                attempts+=1
                if attempts>16: break
                try:
                    fetch_clip(item,raw)
                    p=probe(raw); v=next(v for v in p["streams"] if v["codec_type"]=="video")
                    length=seconds(raw)
                    if min(v["width"],v["height"])<480 or length<sec*.85: continue
                    # Slow down a slightly short moving clip by at most 15%; no stills.
                    factor=max(1,sec/length)
                    available=max(0,length-sec/factor)
                    offset=min(available,available*.20)
                    used.add(item["id"]); selected.append((raw,sec,offset,factor))
                    credits.append({**item,"scene":i+1,"changes":"Trim, scale, blurred background, mute original audio; minor retime if needed","start_seconds":round(offset,2),"speed_factor":round(1/factor,3)})
                    print("Selected scene",i+1,item["title"],flush=True)
                    break
                except (OSError,ValueError,StopIteration,KeyError,RuntimeError,subprocess.CalledProcessError) as e:
                    print("Candidate skipped:",item["id"],type(e).__name__,flush=True)
            else:
                raise RuntimeError("No eligible moving clip for scene "+str(i+1))
            if len(selected)!=i+1: raise RuntimeError("Candidate budget exhausted for scene "+str(i+1))
        for i,(raw,sec,offset,factor) in enumerate(selected):
            vf=f"[0:v]setpts={factor:.6f}*PTS,split=2[b][f];[b]scale=1080:1920:force_original_aspect_ratio=increase,crop=1080:1920,boxblur=22:4[bg];[f]scale=1080:1920:force_original_aspect_ratio=decrease:force_divisible_by=2[fg];[bg][fg]overlay=(W-w)/2:(H-h)/2,setsar=1,fps=30,format=yuv420p[v]"
            run("ffmpeg","-v","error","-y","-ss",f"{offset:.3f}","-i",raw,"-i",w/f"voice{i}.wav","-filter_complex_threads","2","-filter_complex",vf,"-map","[v]","-map","1:a:0","-af",f"atempo={speed:.5f},apad","-t",f"{sec:.6f}","-c:v","libx264","-threads","2","-preset","veryfast","-crf","22","-c:a","aac","-ar","48000","-ac","2",w/f"scene{i}.mp4")
            print("Encoded scene",i+1,flush=True)
        (w/"concat.txt").write_text("".join(f"file 'scene{i}.mp4'\n" for i in range(len(scenes))),encoding="utf8")
        run("ffmpeg","-v","error","-y","-f","concat","-safe","0","-i",w/"concat.txt","-c","copy",w/"joined.mp4")
        run("ffmpeg","-v","error","-y","-i",w/"joined.mp4","-vn","-ar","16000","-ac","1",w/"speech.wav")
        score=make_captions(asr_engine(),w/"speech.wav"," ".join(s["text"] for s in scenes),w/"captions.srt")
        run("ffmpeg","-v","error","-y","-i",w/"joined.mp4","-vf",f"subtitles={w/'captions.srt'}:force_style='FontName=DejaVu Sans,FontSize=16,Outline=2,Alignment=2,MarginV=65'","-af","loudnorm=I=-16:TP=-1.5:LRA=7","-c:v","libx264","-threads","2","-preset","veryfast","-crf","22","-c:a","aac","-b:a","160k","-movflags","+faststart",OUT/"preview.mp4")
        d=check_format(OUT/"preview.mp4",45,60,1080,1920)
        (OUT/"captions.srt").write_bytes((w/"captions.srt").read_bytes())
        (OUT/"credits.json").write_text(json.dumps({"status":"PREVIEW_ONLY","duration":d,"transcript_similarity":score,"credits":credits,"NASA_candidates_not_used":discovery, "version":"4.1","research":plan["research"],"tts":"https://huggingface.co/pnnbao-ump/VieNeu-TTS-v3-Turbo","notes":"Review audio, captions, sources, attribution, visual relevance and third party rights. No automatic publication."},ensure_ascii=False,indent=2),encoding="utf8")
if __name__=="__main__":
    p=argparse.ArgumentParser(); p.add_argument("--smoke",action="store_true"); a=p.parse_args()
    smoke() if a.smoke else preview()
