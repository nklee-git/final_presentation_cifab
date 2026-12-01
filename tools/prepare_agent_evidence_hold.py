"""Create the slide-24 presentation-only recording; preserve the source MP4.
Exact 30-fps edit: source [0,84), frame 2520 held for 360 frames,
source [90.4,end). Output time = source time + 5.6s after the edit.
The original recording was muted on the presentation page; this derivative is silent.
"""
import argparse
import hashlib
import json
import subprocess
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
VIDEO=ROOT/"assets/video"
SOURCE=VIDEO/"fab-agent-ai.mp4"
OUTPUT=VIDEO/"fab-agent-ai-presentation.mp4"
MANIFEST=ROOT/"data/agent-demo-edit.json"
SOURCE_SHA="48147f338dc7470f5cd02afe3c527ae3e780a562db1dd7096498bf4ca8ec317e"
FPS=30
SOURCE_FRAMES=5093
HOLD_FRAME=2520
HOLD_LENGTH=360
RESUME_FRAME=2712
OUTPUT_RESUME=HOLD_FRAME+HOLD_LENGTH
FRAMES=OUTPUT_RESUME+SOURCE_FRAMES-RESUME_FRAME

def sha(path):
    with path.open("rb") as f:return hashlib.file_digest(f,"sha256").hexdigest()
def probe(path):
    return json.loads(subprocess.check_output(["ffprobe","-v","error","-select_streams","v:0","-show_entries","stream=codec_name,width,height,avg_frame_rate,nb_frames,duration","-of","json",str(path)]))["streams"][0]
def assert_source():
    assert sha(SOURCE)==SOURCE_SHA,"original recording differs"
def capture(path,frame):
    # Compare normalized grayscale samples; H.264 re-encoding can introduce tiny changes.
    return subprocess.check_output(["ffmpeg","-hide_banner","-loglevel","error","-ss",f"{frame/FPS:.8f}","-i",str(path),"-frames:v","1","-vf","scale=480:212,format=gray","-f","rawvideo","-"],stderr=subprocess.PIPE)
def mad(a,b):
    assert len(a)==len(b)==480*212
    return sum(abs(x-y) for x,y in zip(a,b))/len(a)
def verify_frames(path):
    p=probe(path)
    assert (p["codec_name"],p["width"],p["height"],p["avg_frame_rate"],int(p["nb_frames"]))==("h264",1912,846,"30/1",FRAMES),p
    ref=capture(SOURCE,HOLD_FRAME)
    held=[capture(path,i) for i in (HOLD_FRAME,HOLD_FRAME+60,HOLD_FRAME+180,OUTPUT_RESUME-2)]
    assert max(mad(ref,x) for x in held)<2.0,"freeze differs from original"
    assert max(mad(held[0],x) for x in held)<.65,"hold frames changed"
    for dst,src in [(0,0),(1710,1710),(OUTPUT_RESUME,RESUME_FRAME),(OUTPUT_RESUME+90,RESUME_FRAME+90),(OUTPUT_RESUME+360,RESUME_FRAME+360),(FRAMES-2,SOURCE_FRAMES-2)]:
        distance=mad(capture(path,dst),capture(SOURCE,src))
        assert distance<2.0,(dst,src,distance)
    print("PASS exact 12-second freeze from real frame 2520, resumed footage correspondence, 5261 frames")
    return p
def check():
    assert_source()
    m=json.loads(MANIFEST.read_text(encoding="utf-8"))
    assert m["source_sha256"]==SOURCE_SHA and m["frames"]==FRAMES and m["hold_source_frame"]==HOLD_FRAME and m["hold_output_frames"]==HOLD_LENGTH and m["resume_source_frame"]==RESUME_FRAME and m["resume_output_frame"]==OUTPUT_RESUME
    assert OUTPUT.is_file() and OUTPUT.stat().st_size==m["size_bytes"] and sha(OUTPUT)==m["sha256"]
    print("PASS original and presentation-edited MP4 hashes; hold mapping verified")
def main():
    ap=argparse.ArgumentParser()
    ap.add_argument("--check",action="store_true")
    ap.add_argument("--verify-frames",action="store_true")
    args=ap.parse_args()
    if args.check or args.verify_frames:
        check()
        if args.verify_frames:verify_frames(OUTPUT)
        return
    assert_source()
    p=probe(SOURCE);assert int(p["nb_frames"])==SOURCE_FRAMES and p["avg_frame_rate"]=="30/1",p
    tmp=OUTPUT.with_name("fab-agent-ai-presentation.tmp.mp4")
    graph=f"[0:v]split=3[a][b][c];[a]trim=end_frame={HOLD_FRAME},setpts=PTS-STARTPTS[a0];[b]trim=start_frame={HOLD_FRAME}:end_frame={HOLD_FRAME+1},setpts=PTS-STARTPTS,tpad=stop_mode=clone:stop={HOLD_LENGTH-1}[b0];[c]trim=start_frame={RESUME_FRAME},setpts=PTS-STARTPTS[c0];[a0][b0][c0]concat=n=3:v=1:a=0,setpts=N/(30*TB)[out]"
    try:
        subprocess.run(["ffmpeg","-hide_banner","-loglevel","error","-y","-threads","4","-i",str(SOURCE),"-filter_complex_threads","2","-filter_complex",graph,"-map","[out]","-c:v","libx264","-threads","4","-preset","veryfast","-crf","17","-pix_fmt","yuv420p","-r","30","-fps_mode","cfr","-movflags","+faststart","-an",str(tmp)],check=True)
        verify_frames(tmp)
        assert tmp.stat().st_size<95_000_000,"GitHub regular file limit"
        tmp.replace(OUTPUT)
        MANIFEST.write_text(json.dumps({"source":"assets/video/fab-agent-ai.mp4","source_sha256":SOURCE_SHA,"output":"assets/video/fab-agent-ai-presentation.mp4","sha256":sha(OUTPUT),"size_bytes":OUTPUT.stat().st_size,"fps":FPS,"frames":FRAMES,"duration_seconds":FRAMES/FPS,"hold_source_frame":HOLD_FRAME,"hold_output_frames":HOLD_LENGTH,"resume_source_frame":RESUME_FRAME,"resume_output_frame":OUTPUT_RESUME,"post_edit_shift_seconds":5.6},indent=2)+"\n",encoding="utf-8")
        check()
    finally:
        tmp.unlink(missing_ok=True)
if __name__=="__main__":main()
