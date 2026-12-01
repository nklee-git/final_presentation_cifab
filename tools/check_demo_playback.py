"""Acceptance test for the built Si:FAB presentation, using real Chrome."""
from functools import partial
from http.server import ThreadingHTTPServer, SimpleHTTPRequestHandler
from pathlib import Path
import re
from threading import Thread
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]
class Handler(SimpleHTTPRequestHandler):
    def log_message(self, *_):
        pass

    def send_head(self):
        self._remaining = None
        header = self.headers.get("Range")
        path = Path(self.translate_path(self.path))
        if not header or path.suffix.lower() != ".mp4" or not path.is_file():
            return super().send_head()
        size = path.stat().st_size
        match = re.fullmatch(r"bytes=(\d+)-(\d*)", header)
        if not match:
            return super().send_head()
        start = int(match.group(1))
        end = min(int(match.group(2)) if match.group(2) else size - 1, size - 1)
        if start > end:
            self.send_response(416)
            self.send_header("Content-Range", f"bytes */{size}")
            self.end_headers()
            return None
        f = path.open("rb")
        f.seek(start)
        self._remaining = end - start + 1
        self.send_response(206)
        self.send_header("Content-Type", "video/mp4")
        self.send_header("Accept-Ranges", "bytes")
        self.send_header("Content-Range", f"bytes {start}-{end}/{size}")
        self.send_header("Content-Length", str(self._remaining))
        self.end_headers()
        return f

    def copyfile(self, source, outputfile):
        try:
            if self._remaining is None:
                return super().copyfile(source, outputfile)
            remaining = self._remaining
            while remaining:
                block = source.read(min(remaining, 256 * 1024))
                if not block:
                    break
                outputfile.write(block)
                remaining -= len(block)
        except (BrokenPipeError, ConnectionResetError):
            # Chrome cancels previous range requests during seeking.
            pass

REPORT = ROOT / "review-output"
REPORT.mkdir(exist_ok=True)

def layout(page,sid,rect=None,zoomed=False,highlight=None):
    result=page.locator("#"+sid).evaluate("""(s,args)=>{
      const [rect,highlight]=args;
      const q=x=>s.querySelector(x),B=e=>e.getBoundingClientRect();
      const area=B(q('[data-demo-viewport]')),plane=B(q('[data-demo-plane]')),stage=B(q('.stage'));
      const head=B(q('.zhead')),card=B(q('[data-demo-card]')),dots=B(q('.gd-steps')),ctrl=B(q('.gd-footer'));
      const within=(a,b,t=3)=>a.left>=b.left-t&&a.top>=b.top-t&&a.right<=b.right+t&&a.bottom<=b.bottom+t;
      const sep=(a,b)=>a.right<=b.left+1||b.right<=a.left+1||a.bottom<=b.top+1||b.bottom<=a.top+1;
      const v=q('video'),f=q('[data-demo-frame]'),hud=document.querySelector('.hud-bar');
      const spot=q('[data-demo-spotlight]'), ring=q('[data-demo-focus-ring]');
      const b=q('[data-demo-card]'),h2=q('.zhead h2'),range=document.createRange();range.selectNodeContents(h2);
      const target=rect?{left:plane.left+rect[0]*plane.width,top:plane.top+rect[1]*plane.height,right:plane.left+(rect[0]+rect[2])*plane.width,bottom:plane.top+(rect[1]+rect[3])*plane.height}:plane;
      const hr=highlight?{left:plane.left+highlight[0]*plane.width,top:plane.top+highlight[1]*plane.height,right:plane.left+(highlight[0]+highlight[2])*plane.width,bottom:plane.top+(highlight[1]+highlight[3])*plane.height}:null;
      const ringRect=B(ring),ringActive=!ring.hidden&&Number(getComputedStyle(ring).opacity)>.02;
      const ringSafe=ring.hidden||(within(ringRect,area)&&(!hr||within(hr,ringRect))&&getComputedStyle(ring).pointerEvents==='none'&&parseFloat(getComputedStyle(ring).borderTopWidth)>=3&&getComputedStyle(ring).borderTopColor===getComputedStyle(ring).color&&ring.dataset.accent==='cyan');
      return {ringActive,ringSafe,safe:[area,head,card,dots,ctrl].every(r=>within(r,stage))&&[head,card,dots,ctrl].every(r=>sep(r,area))&&[dots,ctrl].every(r=>sep(r,card))&&sep(dots,ctrl),
        hud:!hud||[area,card,dots,ctrl].every(r=>sep(r,B(hud))),
        text:b.scrollHeight<=b.clientHeight+3&&b.scrollWidth<=b.clientWidth+3&&within(range.getBoundingClientRect(),head),
        target:within(target,area),aspect:Math.abs(plane.width/plane.height-v.videoWidth/v.videoHeight)<.02,
        noBox:!s.querySelector('[data-demo-highlight],.sb-content,.sb-metric,.zhl'),spotActive:!spot.hidden&&spot.dataset.active==='true',spotSafe:spot.hidden||(within(B(spot),area)&&getComputedStyle(spot).pointerEvents==='none'&&getComputedStyle(ring).boxShadow.includes('4000px')),zoom:Number(f.dataset.cameraZoom),state:f.dataset.focusState};
    }""",[rect,highlight])
    assert all(result[k] for k in ("safe","hud","text","target","aspect","noBox","spotSafe","ringSafe")), f"{sid}: {result}"
    assert (result["zoom"]>1.03 if zoomed else abs(result["zoom"]-1)<.01),result
    assert result["spotActive"]==zoomed and result["ringActive"]==zoomed, result
    return result["zoom"]

def seek(page,sid,t):
    page.locator("#"+sid+" video").evaluate("(v,t)=>{v.currentTime=t;}",t)
    page.wait_for_function("([id,t])=>{const v=document.querySelector('#'+id+' video');return !v.seeking&&v.readyState>=2&&Math.abs(v.currentTime-t)<.3}",arg=[sid,t],timeout=20000)

def main():
    import json
    cues=json.loads((ROOT/"data/demo-cues.json").read_text(encoding="utf-8"))
    tracks=json.loads((ROOT/"data/demo-focus-tracks.json").read_text(encoding="utf-8"))
    notes=json.loads((ROOT/"data/demo-notes.json").read_text(encoding="utf-8"))
    assert "각 근거 버튼을 클릭하면" in cues["agent-demo"][7]["note"]
    assert cues["agent-demo"][7]["at"]==83 and cues["agent-demo"][8]["at"]==96
    assert tracks["agent-demo"][3]["start"]<=57 and tracks["agent-demo"][3]["end"]>=82
    assert tracks["agent-demo"][4]["start"]==83 and tracks["agent-demo"][4]["end"]>=95
    assert tracks["agent-demo"][4]["highlight"][1]>=.73
    assert all("근거 5" not in x["title"] for x in cues["agent-demo"])
    assert cues["agent-demo"][12]["title"]=="확인되지 않은 점"
    assert "요청 대상과 데이터 시점" in notes["agent"]
    assert "그 시뮬레이션이 바로 FAB-timize" in cues["fabtimize-demo"][0]["note"]
    assert "전환할 필요" in cues["bmpm"][2]["note"] and cues["bmpm"][3]["note"]=="저희는 시뮬레이션을 통해 그 효과를 비교하고 검토합니다."
    for sid,cs in cues.items():
        expected="\n\n".join((c["title"]+"\n" if sid.endswith("-demo") else "")+c["note"] for c in cs)
        assert notes[sid]==expected,sid
    assert "미래에 발생할" in notes["act-future"] and "사후보전" in notes["bmpm"]
    for sid,ts in tracks.items():
        assert all(0<x["spotlight"]<=.42 and len(x["highlight"])==4 for x in ts)
        assert all(x["start"]<x["end"] and x["fade"]>0 and x["end"]-x["start"]>=2*x["fade"] and 1<x["maxZoom"]<=2 for x in ts)
        assert all(a["end"]<=b["start"] for a,b in zip(ts,ts[1:]))
        assert all(min(x["rect"])>=0 and x["rect"][0]+x["rect"][2]<=1 and x["rect"][1]+x["rect"][3]<=1 for x in ts)
    server=ThreadingHTTPServer(("127.0.0.1",0),partial(Handler,directory=str(ROOT)))
    Thread(target=server.serve_forever,daemon=True).start()
    url=f"http://127.0.0.1:{server.server_port}/index.html"
    try:
        with sync_playwright() as pw:
            browser=pw.chromium.launch(channel="chrome",headless=True)
            ctx=browser.new_context(viewport={"width":1600,"height":900},reduced_motion="reduce")
            ctx.route("**/*",lambda route:route.continue_() if route.request.url.startswith(("http://127.0.0.1:","data:")) else route.abort())
            page=ctx.new_page();errors=[]
            page.on("pageerror",lambda e:errors.append(str(e)))
            page.goto(url+"#agent-demo",wait_until="domcontentloaded")
            page.wait_for_selector("#agent-demo.is-current",state="attached")
            assert page.locator(".scene").count()==67
            assert page.locator("#fabtimize").count()==0
            assert page.locator("#agent").count()==1
            assert page.locator("#act-future").count()==1
            assert page.locator("#bmpm").count()==1
            assert page.locator("#infra-docker").count()==1
            assert page.locator("#infra-scale").count()==1
            assert page.locator("[id^='mobile-']").count()==0
            assert page.locator("#app-69").count()==1
            assert page.locator("#app-71").count()==1
            with page.expect_popup() as info:page.keyboard.press("g")
            popup=info.value
            popup.on("pageerror",lambda e:errors.append("prompter: "+str(e)))
            popup.wait_for_selector(".pv-prompter",state="attached")
            def jump(sid):
                pos=page.locator("#"+sid).get_attribute("data-pos")
                for digit in pos:page.keyboard.press(digit)
                page.keyboard.press("Enter")
                page.wait_for_selector("#"+sid+".is-current",state="attached")
            def expect(sid,i):
                c=cues[sid][i]
                page.wait_for_function("([id,title])=>document.querySelector('#'+id+' [data-demo-title]').textContent===title",arg=[sid,c["title"]],timeout=15000)
                popup.wait_for_function("(title)=>document.querySelector('.pv-cue')?.textContent.startsWith(title)",arg=c["title"],timeout=15000)
                popup.wait_for_function("(note)=>Array.from(document.querySelector('.pv-notes').childNodes).filter(n=>n.nodeType===3).map(n=>n.textContent).join('')===note",arg=c["note"],timeout=15000)
            for sid,pos in [("agent",23),("agent-demo",24),("act-future",25),("bmpm",26),("fabtimize-demo",27)]:
                assert page.locator("#"+sid).get_attribute("data-pos")==str(pos)
            assert page.locator("#result").get_attribute("data-pos")=="28"
            # Existing presentation steps are used only for the three owned non-video scenes.
            for width,height in [(1600,900),(1280,720),(1920,1080)]:
                page.set_viewport_size({"width":width,"height":height})
                for sid in ["agent","act-future","bmpm"]:
                    jump(sid)
                    scene=page.locator("#"+sid)
                    page.wait_for_function("(id)=>document.querySelector('#'+id).dataset.curstep==='0'",arg=sid)
                    for i,c in enumerate(cues[sid]):
                        page.wait_for_function("([id,i])=>Number(document.querySelector('#'+id).dataset.curstep)===i",arg=[sid,i])
                        popup.wait_for_function("(note)=>Array.from(document.querySelector('.pv-notes').childNodes).filter(n=>n.nodeType===3).map(n=>n.textContent).join('')===note",arg=c["note"],timeout=15000)
                        result=scene.evaluate("""(s,i)=>{
                          const active=e=>getComputedStyle(e).visibility!=='hidden'&&Number(getComputedStyle(e).opacity)>.9;
                          const parts=[...s.querySelectorAll('[data-step],[data-only]')];
                          const wanted=e=>e.dataset.step!==undefined?Number(e.dataset.step)<=i:e.dataset.only.split(',').map(Number).includes(i);
                          const actual=parts.every(e=>wanted(e)===e.classList.contains('on'));
                          const hidden=parts.filter(e=>!wanted(e)).every(e=>!active(e));
                          const stage=s.querySelector('.stage').getBoundingClientRect();
                          const bounds=parts.filter(wanted).filter(e=>e.getBoundingClientRect().width>0).every(e=>{const r=e.getBoundingClientRect();return r.left>=stage.left-2&&r.top>=stage.top-2&&r.right<=stage.right+2&&r.bottom<=stage.bottom+2});
                          return {actual,hidden,bounds};
                        }""",i)
                        assert all(result.values()),(sid,i,width,result)
                        if sid=="bmpm":
                            page.wait_for_function("""([id,step])=>{const s=document.querySelector('#'+id);return [...s.querySelectorAll('.lane[data-step]')].every(l=>[...l.querySelectorAll('.lev')].every(e=>Number(getComputedStyle(e).opacity)>(Number(l.dataset.step)<=step?.99:-1)&&((Number(l.dataset.step)<=step)||Number(getComputedStyle(e).opacity)<.01)));}""",arg=[sid,i],timeout=10000)
                            for lane in scene.locator(".lane[data-step].on").all():
                                assert lane.evaluate("""l=>{const b=l.getBoundingClientRect();return [...l.querySelectorAll('.lev')].every(e=>{const r=e.getBoundingClientRect();return r.left>=b.left-1&&r.right<=b.right+1&&r.top>=b.top-1&&r.bottom<=b.bottom+1})}"""),"BM/PM marker clipped"

                        if sid=="agent" and i>=1:
                            typography=scene.evaluate("""(s)=>{
                              const q=x=>s.querySelector(x), B=e=>e.getBoundingClientRect();
                              const chat=q('.os-chat'),side=q('.os-ai-side');
                              const inside=(a,b,p=0)=>a.left>=b.left+p-1&&a.right<=b.right-p+1&&a.top>=b.top+p-1&&a.bottom<=b.bottom-p+1;
                              const textInside=e=>{
                                const rng=document.createRange();rng.selectNodeContents(e);
                                const rects=[...rng.getClientRects()];const b=B(e);
                                return rects.every(r=>inside(r,b,3))&&e.scrollHeight<=e.clientHeight+2&&e.scrollWidth<=e.clientWidth+2;
                              };
                              const nodes=[...chat.children],visible=nodes.filter(e=>getComputedStyle(e).visibility!=='hidden');
                              const cards=[...side.children].filter(e=>getComputedStyle(e).visibility!=='hidden');
                              const fit=visible.every(e=>inside(B(e),B(chat),4))&&cards.every(e=>inside(B(e),B(side)));
                              return {fit,bubble:textInside(q('.msg.user')),answer:textInside(q('.msg.bot')),cards:cards.every(e=>[...e.querySelectorAll('.n,h3,p')].every(t=>{const rng=document.createRange();rng.selectNodeContents(t);return [...rng.getClientRects()].every(r=>inside(r,B(e),4))&&t.scrollWidth<=t.clientWidth+2})),equalHeight:Math.abs(B(chat).height-B(side).height)<3,
                                vertical:visible.slice(1).every((e,j)=>B(visible[j]).bottom<=B(e).top+1)};
                            }""")
                            if not all(typography.values()):scene.locator('.stage').screenshot(path=str(REPORT/f'typography-failure-{sid}-{width}-{i}.png'))
                            assert all(typography.values()),(sid,i,width,typography)

                        if width==1600:scene.locator(".stage").screenshot(path=str(REPORT/f"owned-{sid}-{i}.png"))
                        if i+1<len(cues[sid]):popup.keyboard.press("ArrowRight")
                    popup.keyboard.press("ArrowLeft")
                    page.wait_for_function("([id,i])=>Number(document.querySelector('#'+id).dataset.curstep)===i",arg=[sid,len(cues[sid])-2])
                print(f"PASS 10 non-video reveal stages and prompter at {width}x{height}",flush=True)
            page.set_viewport_size({"width":1600,"height":900})
            print("PASS presenter slides 23–27 and revised narration",flush=True)
            for sid,duration,filename in [("agent-demo",175.37,"fab-agent-ai-presentation.mp4"),("fabtimize-demo",70.93,"fab-timize.mp4")]:
                jump(sid);scene=page.locator("#"+sid);video=scene.locator("video")
                assert video.locator("source").get_attribute("src")=="assets/video/"+filename
                page.keyboard.press("r");expect(sid,0)
                if sid=="fabtimize-demo":
                    assert scene.locator("[data-demo-intro]").is_visible()
                    assert scene.locator(".os-intro-compare").is_hidden()
                    scene.locator(".stage").screenshot(path=str(REPORT/"owned-fabtimize-intro-0.png"))
                    popup.keyboard.press("ArrowRight")
                    expect(sid,1)
                    assert scene.locator(".os-intro-compare").is_visible()
                    scene.locator(".stage").screenshot(path=str(REPORT/"owned-fabtimize-intro-1.png"))
                page.keyboard.press("v")
                page.wait_for_function("(id)=>{const v=document.querySelector('#'+id+' video');return !v.paused&&v.readyState>=2&&v.currentTime>.25}",arg=sid,timeout=20000)
                assert abs(video.evaluate("(v)=>v.duration")-duration)<.5
                page.keyboard.press("v");assert video.evaluate("(v)=>v.paused")
                if sid=="fabtimize-demo":assert scene.locator("[data-demo-intro]").is_hidden()
                if sid=="agent-demo":
                    # Real playback starts the evidence focus immediately and holds it while narration advances.
                    seek(page,sid,57.5);expect(sid,5)
                    layout(page,sid,tracks[sid][3]["rect"],True,tracks[sid][3]["highlight"])
                    seek(page,sid,82);expect(sid,6)
                    layout(page,sid,tracks[sid][3]["rect"],True,tracks[sid][3]["highlight"])
                    seek(page,sid,84);expect(sid,7)
                    layout(page,sid,tracks[sid][4]["rect"],True,tracks[sid][4]["highlight"])
                    assert "각 근거 버튼을 클릭하면" in popup.locator(".pv-notes").inner_text()
                    assert scene.evaluate("""s=>{const a=s.querySelector('[data-demo-viewport]').getBoundingClientRect(),p=s.querySelector('[data-demo-plane]').getBoundingClientRect();return a.bottom-p.bottom<22}"""),"evidence detail must not leave an excessive bottom gap"
                    seek(page,sid,95);expect(sid,7)
                    layout(page,sid,tracks[sid][4]["rect"],True,tracks[sid][4]["highlight"])
                    seek(page,sid,97);expect(sid,8)
                    layout(page,sid,tracks[sid][5]["rect"],True,tracks[sid][5]["highlight"])
                    # Read actual decoded video pixels, not just the overlay state.
                    def frame_signature(t):
                        seek(page,sid,t)
                        return video.evaluate("""v=>{const c=document.createElement('canvas');c.width=480;c.height=212;const g=c.getContext('2d',{willReadFrequently:true});g.drawImage(v,0,0,c.width,c.height);return Array.from(g.getImageData(0,0,c.width,c.height).data).filter((_,i)=>i%4===0)}""")
                    still=frame_signature(84.2)
                    for t in [88,92,95.5]:
                        current=frame_signature(t)
                        assert sum(abs(a-b) for a,b in zip(still,current))/len(still)<.65,"actual held video frame moved"
                        expect(sid,7)
                    # Play naturally across the edit and ensure motion and narration resume together.
                    seek(page,sid,95.4)
                    page.keyboard.press("v")
                    page.wait_for_function("(id)=>{const v=document.querySelector('#'+id+' video');return !v.paused&&v.currentTime>=96.8}",arg=sid,timeout=10000)
                    expect(sid,8)
                    page.keyboard.press("v")
                    assert video.evaluate("(v)=>v.paused")
                    layout(page,sid,tracks[sid][5]["rect"],True,tracks[sid][5]["highlight"])
                    scene.locator(".stage").screenshot(path=str(REPORT/"agent-demo-resumed-conclusion.png"))
                    print("PASS evidence narration: actual frozen pixels, 12-second hold, natural playback and conclusion after 96s",flush=True)
                # Check every video cue's exact complete narration (including text after line breaks).
                for i,c in enumerate(cues[sid]):
                    if c["at"]<0:continue
                    seek(page,sid,min(c["at"]+.06,duration-.1));expect(sid,i)
                print(f"PASS {sid} complete narration for all non-intro cues",flush=True)
                k=tracks[sid][0];seek(page,sid,k["start"]-.3)
                page.keyboard.press("v")
                page.wait_for_function("([id,t])=>{const v=document.querySelector('#'+id+' video');return !v.paused&&v.currentTime>t}",arg=[sid,k["start"]+k["fade"]+.1],timeout=10000)
                page.keyboard.press("v")
                assert video.evaluate("(v)=>v.paused")
                layout(page,sid,k["rect"],True,k["highlight"])
                before=video.evaluate("(v)=>v.currentTime")
                page.keyboard.press("z");layout(page,sid,None,False);page.keyboard.press("z")
                assert abs(video.evaluate("(v)=>v.currentTime")-before)<.2
                print(f"PASS {sid} real continuous playback, automatic ramp, pause, zoom toggle",flush=True)
                for width,height in [(1600,900),(1280,720),(1920,1080)]:
                    page.set_viewport_size({"width":width,"height":height})
                    for n,k in enumerate(tracks[sid]):
                        t=(k["start"]+k["end"])/2
                        seek(page,sid,t)
                        z=layout(page,sid,k["rect"],True)
                        i=max(i for i,c in enumerate(cues[sid]) if c["at"]<=t)
                        expect(sid,i)
                        if width==1600:
                            scene.locator(".stage").screenshot(path=str(REPORT/f"{sid}-{n:02d}.png"))
                            if n==4:
                                scene.locator("[data-demo-focus-ring]").evaluate("(e)=>e.style.visibility='hidden'")
                                scene.locator("[data-demo-spotlight]").evaluate("(e)=>e.style.visibility='hidden'")
                                scene.locator(".stage").screenshot(path=str(REPORT/f"{sid}-{n:02d}-no-emphasis.png"))
                                scene.locator("[data-demo-focus-ring]").evaluate("(e)=>e.style.visibility=''")
                                scene.locator("[data-demo-spotlight]").evaluate("(e)=>e.style.visibility=''")
                        seek(page,sid,k["start"]+k["fade"]*.5)
                        zmid=layout(page,sid,k["rect"],True)
                        assert 1<zmid<z, (zmid,z)
                        seek(page,sid,k["end"]+.03)
                        layout(page,sid,None,False)
                    print(f"PASS {sid} {len(tracks[sid])} focus windows, ramp and safe bounds at {width}x{height}",flush=True)
                page.keyboard.press("r");expect(sid,0)
                popup.keyboard.press("ArrowRight")
                expect(sid,1)
                if not video.evaluate("(v)=>v.paused"):page.keyboard.press("v")
                page.keyboard.press("v")
                page.wait_for_function("(id)=>!document.querySelector('#'+id+' video').paused",arg=sid)
                popup.keyboard.press("Shift+ArrowRight")
                page.wait_for_selector(f"#{'act-future' if sid=='agent-demo' else 'result'}.is-current",state="attached")
                assert video.evaluate("(v)=>v.paused")
            assert not errors,errors
            browser.close()
    finally:
        server.shutdown();server.server_close()
    print("PASS all continuous-video and prompter acceptance",flush=True)
if __name__=="__main__":main()
