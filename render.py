"""Manual preview only: no upload or publishing."""
import json, os, re, subprocess, tempfile, textwrap
from pathlib import Path
from xml.sax.saxutils import escape
from urllib.request import Request, urlopen
from urllib.parse import urlencode, urlparse
ROOT = Path(__file__).resolve().parent
OUT = ROOT / "output"
def run(*args):
    subprocess.run([str(x) for x in args], check=True, stdout=subprocess.DEVNULL)
def duration(path):
    return float(subprocess.check_output(["ffprobe","-v","error","-show_entries","format=duration","-of","csv=p=0",str(path)],text=True).strip())
def request(url, headers=None, data=None, cap=40*1024*1024):
    if urlparse(url).scheme != "https": raise ValueError("HTTPS required")
    with urlopen(Request(url, headers=headers or {}, data=data),timeout=60) as r:
        result=r.read(cap+1)
        if len(result)>cap: raise ValueError("Response too large")
        return result
def synth(text,path,key,region):
    if not re.fullmatch(r"[a-z0-9]+",region): raise ValueError("Invalid region")
    ssml=f'<speak version="1.0" xml:lang="vi-VN"><voice name="vi-VN-NamMinhNeural"><prosody rate="-2%">{escape(text)}</prosody></voice></speak>'
    path.write_bytes(request(f"https://{region}.tts.speech.microsoft.com/cognitiveservices/v1",{"Ocp-Apim-Subscription-Key":key,"Content-Type":"application/ssml+xml","X-Microsoft-OutputFormat":"riff-24khz-16bit-mono-pcm"},ssml.encode(),5*1024*1024))
def select_clip(query,seconds,key,used):
    params=urlencode({"query":query,"orientation":"portrait","per_page":15})
    results=json.loads(request("https://api.pexels.com/v1/videos/search?"+params,{"Authorization":key},cap=3*1024*1024))
    for v in results.get("videos",[]):
        if v["id"] in used or v.get("duration",0)<seconds: continue
        files=[f for f in v.get("video_files",[]) if f.get("file_type")=="video/mp4" and (f.get("width") or 0)>=540 and (f.get("width") or 0)<=(f.get("height") or 0)<=1920 and urlparse(f.get("link","")).hostname in ("videos.pexels.com","www.pexels.com","player.vimeo.com")]
        if files:
            f=max(files,key=lambda x:x["width"]*x["height"]); used.add(v["id"])
            return f["link"],{"id":v["id"],"url":v["url"],"creator":v.get("user",{}).get("name"),"query":query,"license":"https://www.pexels.com/license/"}
    raise RuntimeError("No suitable distinct clip: "+query)
def timestamp(seconds):
    ms=round(seconds*1000); h,ms=divmod(ms,3600000); m,ms=divmod(ms,60000); s,ms=divmod(ms,1000)
    return f"{h:02}:{m:02}:{s:02},{ms:03}"
def main():
    if os.getenv("ALLOW_FREE_PREVIEW")!="yes": raise SystemExit("Free-tier opt-in required.")
    key=os.environ["AZURE_SPEECH_KEY"]; region=os.environ["AZURE_SPEECH_REGION"]; pexels=os.environ["PEXELS_API_KEY"]
    plan=json.loads((ROOT/"storyboard.json").read_text(encoding="utf-8")); scenes=plan["scenes"]
    if not 6<=len(scenes)<=12 or sum(len(s["narration"]) for s in scenes)>1800: raise ValueError("Invalid storyboard size")
    OUT.mkdir(exist_ok=True)
    with tempfile.TemporaryDirectory() as d:
        w=Path(d); used=set(); sources=[]; subtitles=[]; elapsed=0
        for i,s in enumerate(scenes):
            voice=w/f"{i}.wav"; synth(s["narration"],voice,key,region); sec=(int((duration(voice)+.15)*30)+1)/30
            url,credit=select_clip(s["query"],sec,pexels,used); sources.append(credit)
            clip=w/f"raw{i}.mp4"; clip.write_bytes(request(url))
            words=s["narration"].split(); chunks=[words[j:j+7] for j in range(0,len(words),7)]
            start=elapsed
            for j,chunk in enumerate(chunks):
                end=elapsed+sec*(j+1)/len(chunks)
                subtitles.append(f"{len(subtitles)+1}\n{timestamp(start)} --> {timestamp(end)}\n"+"\n".join(textwrap.wrap(" ".join(chunk),28))+"\n"); start=end
            run("ffmpeg","-hide_banner","-loglevel","error","-y","-i",clip,"-i",voice,"-map","0:v:0","-map","1:a:0","-vf","scale=1080:1920:force_original_aspect_ratio=increase,crop=1080:1920,setsar=1,fps=30","-af","apad","-t",f"{sec:.6f}","-c:v","libx264","-preset","fast","-crf","21","-pix_fmt","yuv420p","-c:a","aac","-ar","48000","-ac","2",w/f"scene{i}.mp4")
            elapsed+=sec
        if not 45<=elapsed<=60: raise RuntimeError(f"Duration {elapsed:.1f}s outside 45-60s; revise storyboard.")
        (w/"list.txt").write_text("".join(f"file 'scene{i}.mp4'\n" for i in range(len(scenes))))
        (w/"captions.srt").write_text("\n".join(subtitles),encoding="utf-8")
        run("ffmpeg","-hide_banner","-loglevel","error","-y","-f","concat","-safe","0","-i",w/"list.txt","-vf",f"subtitles={w/'captions.srt'}:force_style='FontName=DejaVu Sans,FontSize=18,Outline=2,Alignment=2,MarginV=68'","-af","loudnorm=I=-16:TP=-1.5:LRA=7","-c:v","libx264","-preset","fast","-crf","21","-pix_fmt","yuv420p","-c:a","aac","-b:a","160k","-movflags","+faststart",OUT/"preview.mp4")
        (OUT/"captions.srt").write_text((w/"captions.srt").read_text(encoding="utf-8"),encoding="utf-8")
        (OUT/"review.json").write_text(json.dumps({"status":"PREVIEW_ONLY_REVIEW_REQUIRED","duration":duration(OUT/"preview.mp4"),"sources":sources,"research_sources":plan.get("sources",[]),"notes":["Review pronunciation, visual relevance and rights.","Captions approximate; no publication."]},ensure_ascii=False,indent=2),encoding="utf-8")
if __name__=="__main__": main()
