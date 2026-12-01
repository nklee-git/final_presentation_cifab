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

def check_layout(page, sid, cue, story, full=False):
    scene=page.locator("#"+sid)
    result=scene.evaluate("""(s,args)=>{
      const [cue,story,full]=args, q=x=>s.querySelector(x), B=e=>e.getBoundingClientRect();
      const stage=B(q('.stage')), area=B(q('[data-demo-viewport]'));
      const card=B(q('[data-demo-card]')),head=B(q('.zhead')),dots=B(q('.gd-steps')),ctrl=B(q('.gd-footer'));
      const within=(a,b,t=2)=>a.left>=b.left-t&&a.top>=b.top-t&&a.right<=b.right+t&&a.bottom<=b.bottom+t;
      const sep=(a,b)=>a.right<=b.left+1||b.right<=a.left+1||a.bottom<=b.top+1||b.bottom<=a.top+1;
      const noClip=e=>e.scrollHeight<=e.clientHeight+3&&e.scrollWidth<=e.clientWidth+3;
      const hud=document.querySelector('.hud-bar');
      const imgs=[...s.querySelectorAll('[data-storyboard-content] img')];
      const metrics=[...s.querySelectorAll('.sb-metric')];
      const captions=[...s.querySelectorAll('.sb-label')];
      const expected=cue.intro?0:full?1:story.panels.length;
      const valid=within(area,stage)&&within(card,stage)&&within(dots,stage)&&within(ctrl,stage)&&within(head,stage)
          &&[head,card,dots,ctrl].every(x=>sep(area,x))&&[dots,ctrl].every(x=>sep(card,x))&&sep(dots,ctrl);
      const fit=imgs.length===expected&&imgs.every(img=>img.complete&&img.naturalWidth>0&&within(B(img),area)&&getComputedStyle(img).objectFit==='contain');
      const text=[q('[data-demo-card]'),...metrics,...captions].every(noClip);
      const noOverlay=!s.querySelector('[data-demo-highlight]')&&q('[data-storyboard-video]').hidden;
      const h2=q('.zhead h2'),range=document.createRange();range.selectNodeContents(h2);
      return {valid,fit,text,noOverlay,header:within(range.getBoundingClientRect(),head,3),hudSafe:!hud||[area,card,dots,ctrl].every(x=>sep(x,B(hud))),mode:q('[data-demo-frame]').dataset.mode,view:q('[data-demo-frame]').dataset.view,images:imgs.map(x=>[x.naturalWidth,x.naturalHeight])};
    }""",[cue,story,full])
    assert all(result[k] for k in ("valid","fit","text","noOverlay","header","hudSafe")), f"{sid} {cue['at']}: {result}"
    assert result["mode"]=="story" and result["view"]==("full" if full else "detail"),result

def main():
    import json
    cues=json.loads((ROOT/"data/demo-cues.json").read_text(encoding="utf-8"))
    story=json.loads((ROOT/"data/demo-storyboard.json").read_text(encoding="utf-8"))
    server=ThreadingHTTPServer(("127.0.0.1",0),partial(Handler,directory=str(ROOT)))
    Thread(target=server.serve_forever,daemon=True).start()
    url=f"http://127.0.0.1:{server.server_port}/index.html"
    try:
        with sync_playwright() as pw:
            browser=pw.chromium.launch(channel="chrome",headless=True)
            ctx=browser.new_context(viewport={"width":1600,"height":900},reduced_motion="reduce")
            ctx.route("**/*",lambda route:route.continue_() if route.request.url.startswith(("http://127.0.0.1:","data:")) else route.abort())
            page=ctx.new_page()
            errors=[];video_requests=[]
            page.on("pageerror",lambda e:errors.append(str(e)))
            page.on("request",lambda r:video_requests.append(r.url) if "fab-agent-ai.mp4" in r.url or "fab-timize.mp4" in r.url else None)
            page.goto(url+"#agent-demo",wait_until="domcontentloaded")
            page.wait_for_selector("#agent-demo.is-current",state="attached")
            assert page.locator(".scene").count()==61
            assert page.locator("#act-future").count()==1 and page.locator("#bmpm").count()==1
            with page.expect_popup() as info:page.keyboard.press("g")
            popup=info.value
            popup.on("pageerror",lambda e:errors.append("prompter: "+str(e)))
            popup.wait_for_selector(".pv-prompter",state="attached")
            popup.wait_for_function("(title)=>document.querySelector('.pv-cue')?.textContent.startsWith(title)",arg=cues["agent-demo"][0]["title"])
            popup.keyboard.press("t")
            assert popup.locator(".pv-cur").is_visible()
            popup.wait_for_function("()=>document.querySelector('.pv-cur .sb-source')?.naturalWidth>0")
            popup.keyboard.press("t")
            assert popup.locator(".pv-cur").is_hidden()
            popup.keyboard.press("+")
            popup.keyboard.press("m")
            assert popup.locator(".pv-mirrored").count()==1
            popup.keyboard.press("m")
            def jump(sid):
                pos=page.locator("#"+sid).get_attribute("data-pos")
                for digit in pos:page.keyboard.press(digit)
                page.keyboard.press("Enter")
                page.wait_for_selector("#"+sid+".is-current",state="attached")
            def expect(sid,i,full=False):
                c=cues[sid][i];s=story[sid][i]
                page.wait_for_function("([id,i,title])=>{const f=document.querySelector('#'+id);return f.querySelector('[data-demo-title]').textContent===title&&f.querySelector('[data-demo-chapter=\"'+i+'\"]').getAttribute('aria-current')==='true';}",arg=[sid,i,c["title"]],timeout=15000)
                popup.wait_for_function("(title)=>document.querySelector('.pv-cue')?.textContent.startsWith(title)",arg=c["title"],timeout=15000)
                assert c["note"].splitlines()[0] in popup.locator(".pv-notes").inner_text()
                page.wait_for_function("(id)=>Array.from(document.querySelectorAll('#'+id+' [data-storyboard-content] img')).every(i=>i.complete&&i.naturalWidth>0)",arg=sid,timeout=15000)
                check_layout(page,sid,c,s,full)
            for width,height in [(1600,900),(1280,720),(1920,1080)]:
                page.set_viewport_size({"width":width,"height":height})
                for sid,cs in cues.items():
                    jump(sid);scene=page.locator("#"+sid)
                    for i,c in enumerate(cs):
                        scene.locator(f'[data-demo-chapter="{i}"]').click()
                        expect(sid,i)
                        assert scene.locator("video").evaluate("(v)=>v.paused&&!v.getAttribute('src')")
                        if width==1600:
                            scene.locator(".stage").screenshot(path=str(REPORT/(sid+"-"+str(i).zfill(2)+".png")))
                    page.keyboard.press("z")
                    expect(sid,len(cs)-1,full=True)
                    page.keyboard.press("z")
                    expect(sid,len(cs)-1)
                    page.keyboard.press("r")
                    expect(sid,0)
                    popup.keyboard.press("ArrowRight")
                    expect(sid,1)
                    popup.keyboard.press("ArrowLeft")
                    expect(sid,0)
                print(f"PASS {sum(len(c) for c in cues.values())} static cue layouts at {width}x{height}",flush=True)
            assert not video_requests, f"Default storyboard fetched video: {video_requests}"
            print("PASS original screenshot mode needs zero video requests, prompter, reverse navigation and full view",flush=True)
            page.set_viewport_size({"width":1600,"height":900})
            for sid,next_id,duration,filename in [("agent-demo","act-future",169.77,"fab-agent-ai.mp4"),("fabtimize-demo","result",70.93,"fab-timize.mp4")]:
                jump(sid);scene=page.locator("#"+sid);video=scene.locator("video")
                assert video.get_attribute("data-src")=="assets/video/"+filename
                page.keyboard.press("r");page.keyboard.press("v")
                page.wait_for_function("(id)=>{const v=document.querySelector('#'+id+' video');return !v.paused&&v.readyState>=2&&v.currentTime>.25}",arg=sid,timeout=20000)
                assert abs(video.evaluate("(v)=>v.duration")-duration)<.5
                assert scene.locator("[data-storyboard-video]").is_visible()
                page.keyboard.press("v");assert video.evaluate("(v)=>v.paused")
                page.keyboard.press("z");assert scene.locator("[data-storyboard-video]").is_hidden()
                page.keyboard.press("r");expect(sid,0)
                page.keyboard.press("v")
                page.wait_for_function("(id)=>!document.querySelector('#'+id+' video').paused",arg=sid)
                popup.keyboard.press("Shift+ArrowRight")
                page.wait_for_selector("#"+next_id+".is-current",state="attached")
                assert video.evaluate("(v)=>v.paused")
                page.keyboard.press("PageUp")
                page.wait_for_selector("#"+sid+".is-current",state="attached")
                expect(sid,len(cues[sid])-1)
                print(f"PASS {sid} original video fallback, stop, return to still, previous scene",flush=True)
            assert len(video_requests)>0
            assert not errors,errors
            browser.close()
    finally:
        server.shutdown();server.server_close()
    print("PASS all storyboard and prompter acceptance",flush=True)
if __name__=="__main__":main()
