"""Generate original screenshot crops from the two verified source MP4s."""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess

ROOT=Path(__file__).resolve().parents[1]
DATA=ROOT/"data/demo-storyboard.json"
OUT=ROOT/"assets/media/demo-storyboard"
SOURCES={
    "agent-demo":("fab-agent-ai.mp4",1912,846,"48147f338dc7470f5cd02afe3c527ae3e780a562db1dd7096498bf4ca8ec317e"),
    "fabtimize-demo":("fab-timize.mp4",1914,850,"366fcfd6337bc0e60982354d6e3f4cd190c60d0b253d3dbe4655e8e4fd58cc4a"),
}
def digest(p):
    with p.open("rb") as f:return hashlib.file_digest(f,"sha256").hexdigest()
def jobs():
    data=json.loads(DATA.read_text(encoding="utf-8"))
    cues=json.loads((ROOT/"data/demo-cues.json").read_text(encoding="utf-8"))
    assert set(data)==set(SOURCES)==set(cues)
    for sid,items in data.items():
        filename,w,h,sha=SOURCES[sid]
        src=ROOT/"assets/video"/filename
        assert digest(src)==sha, f"Source changed: {filename}"
        assert len(items)==len(cues[sid])
        for i,item in enumerate(items):
            assert item["at"]==cues[sid][i]["at"]
            if item.get("intro"):continue
            yield src,item["at"],[0,0,w,h],OUT/item["full"]
            for p in item["panels"]:
                x,y,rw,rh=p["rect"]
                assert min(x,y)>=0 and min(rw,rh)>0 and x+rw<=1.000001 and y+rh<=1.000001
                l=int(x*w)//2*2;t=int(y*h)//2*2
                right=min(w,round((x+rw)*w)//2*2);bottom=min(h,round((y+rh)*h)//2*2)
                yield src,p["at"],[l,t,right-l,bottom-t],OUT/p["asset"]
def main():
    ap=argparse.ArgumentParser()
    ap.add_argument("--check",action="store_true")
    args=ap.parse_args()
    OUT.mkdir(parents=True,exist_ok=True)
    manifest={}
    for src,at,(x,y,w,h),dst in jobs():
        if not args.check:
            subprocess.run(["ffmpeg","-hide_banner","-loglevel","error","-y","-ss",str(at),"-i",str(src),"-frames:v","1","-vf",f"crop={w}:{h}:{x}:{y}","-c:v","libwebp","-quality","92","-threads","1",str(dst)],check=True)
        assert dst.is_file() and dst.stat().st_size>100 and dst.read_bytes()[:4]==b"RIFF",dst
        manifest[dst.name]={"source":src.name,"at":at,"crop":[x,y,w,h],"sha256":digest(dst)}
    m=OUT/"manifest.json"
    expected=json.dumps(manifest,ensure_ascii=False,sort_keys=True,indent=2)+"\n"
    if args.check:
        assert m.read_text(encoding="utf-8")==expected,"Storyboard asset manifest mismatch"
    else:m.write_text(expected,encoding="utf-8")
    assert set(p.name for p in OUT.glob("*.webp"))==set(manifest),"unexpected storyboard image"
    print(f"PASS {len(manifest)} original screenshot crops / full frames")
if __name__=="__main__":main()
