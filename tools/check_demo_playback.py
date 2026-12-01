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
def check_layout(page, sid, cue, focus):
    result=page.locator("#"+sid).evaluate("""(s,args)=>{
      const [cue,focus]=args, q=x=>s.querySelector(x), B=e=>e.getBoundingClientRect();
      const stage=B(q('.stage')), area=B(q('[data-demo-viewport]'));
      const card=B(q('[data-demo-card]')),head=B(q('.zhead')),dots=B(q('.gd-steps')),ctrl=B(q('.gd-footer'));
      const plane=B(q('[data-demo-plane]')),hl=q('[data-demo-highlight]');
      const sep=(a,b)=>a.right<=b.left+1||b.right<=a.left+1||a.bottom<=b.top+1||b.bottom<=a.top+1;
      const within=(a,b,t=2)=>a.left>=b.left-t&&a.top>=b.top-t&&a.right<=b.right+t&&a.bottom<=b.bottom+t;
      const valid=within(area,stage)&&within(card,stage)&&within(dots,stage)&&within(ctrl,stage)&&within(head,stage)
          &&[head,card,dots,ctrl].every(x=>sep(area,x))&&[dots,ctrl].every(x=>sep(card,x))&&sep(dots,ctrl);
      const hud=document.querySelector('.hud-bar'), hudBox=hud?B(hud):null;
      const hudSafe=!hudBox||[area,card,dots,ctrl].every(x=>sep(x,hudBox));
      const b=q('[data-demo-card]');
      const noClip=b.scrollHeight<=b.clientHeight+2&&b.scrollWidth<=b.clientWidth+2;
      const focusBox=cue.focus||cue.box;
      const mapBox=f=>({left:plane.left+f[0]*plane.width,top:plane.top+f[1]*plane.height,right:plane.left+(f[0]+f[2])*plane.width,bottom:plane.top+(f[1]+f[3])*plane.height});
      const exact=focus?(!hl.hidden&&within(B(hl),area)&&within(mapBox(focusBox),area)&&within(mapBox(cue.box),area)):(hl.hidden&&within(plane,area));
      const h2=q('.zhead h2'),range=document.createRange();range.selectNodeContents(h2);
      const titleFits=within(range.getBoundingClientRect(),head,3);
      return {valid,noClip,exact,titleFits,hudSafe,focusState:q('[data-demo-frame]').dataset.focusState,stage:[stage.width,stage.height],video:[area.width,area.height],card:[card.width,card.height],cardScroll:b.scrollHeight,cardClient:b.clientHeight};
    }""",[cue,focus])
    assert all(result[k] for k in ("valid","noClip","exact","titleFits","hudSafe")), f"{sid} {cue['at']}: {result}"
def audit_team(page,jump):
    import json
    ids=page.locator(".scene:not([data-hidden])").evaluate_all("(xs)=>xs.filter(x=>x.querySelector('[data-zoom]')).map(x=>({id:x.id,steps:Number(x.dataset.steps||0)}))")
    records=[]
    for item in ids:
        sid=item["id"]
        jump(sid)
        for i in range(item["steps"]+1):
            # The current team scene owns its own layout; audit without changing its source.
            page.wait_for_function("([id,i])=>Number(document.querySelector('#'+id).dataset.curstep||0)===i",arg=[sid,i],timeout=15000)
            rec=page.locator("#"+sid).evaluate("""(s,i)=>{
              const B=e=>e.getBoundingClientRect(), st=B(s.querySelector('.stage'));
              const active=e=>!e.dataset.only||e.dataset.only.split(',').map(Number).includes(i);
              const shot=[...s.querySelectorAll('.zshot')].find(active);
              const h=shot?.querySelector('.zhl.on'),cap=[...s.querySelectorAll('.zcap')].find(active);
              const head=[...s.querySelectorAll('.zhead')].find(active),dots=s.querySelector('.zsteps');
              const intersect=(a,b)=>Math.max(0,Math.min(a.right,b.right)-Math.max(a.left,b.left))*Math.max(0,Math.min(a.bottom,b.bottom)-Math.max(a.top,b.top));
              const within=(r)=>r.left>=st.left-2&&r.right<=st.right+2&&r.top>=st.top-2&&r.bottom<=st.bottom+2;
              const r=h?B(h):null, c=cap?B(cap):null;
              return {id:s.id,step:i,highlight:!!h,highlightClipped:r?!within(r):false,captionOverlap:r&&c?Math.round(intersect(r,c)):0,headerOverlap:r&&head?Math.round(intersect(r,B(head))):0,controlsOverlap:r&&dots?Math.round(intersect(r,B(dots))):0,captionClipped:c?!within(c):false};
            }""",i)
            records.append(rec)
            if i==0 or i==item["steps"] or rec["captionOverlap"]>0 or rec["highlightClipped"]:
                page.locator("#"+sid+" .stage").screenshot(path=str(REPORT/("team-"+sid+"-"+str(i)+".png")))
            if i<item["steps"]:page.keyboard.press("ArrowRight")
    (REPORT/"team-layout-audit.json").write_text(json.dumps(records,ensure_ascii=False,indent=2),encoding="utf-8")
    issues=[r for r in records if any(r[k] for k in ("highlightClipped","captionOverlap","headerOverlap","controlsOverlap","captionClipped"))]
    print(f"AUDIT team zoom scenes {len(ids)} / {len(records)} steps; {len(issues)} geometry warnings (not content changes)",flush=True)
    for r in issues:print("TEAM_AUDIT "+json.dumps(r,ensure_ascii=False),flush=True)

def main():
    import json
    server = ThreadingHTTPServer(("127.0.0.1", 0), partial(Handler, directory=str(ROOT)))
    Thread(target=server.serve_forever, daemon=True).start()
    url = f"http://127.0.0.1:{server.server_port}/index.html"
    cues = json.loads((ROOT/"data/demo-cues.json").read_text(encoding="utf-8"))
    try:
        with sync_playwright() as pw:
            browser = pw.chromium.launch(channel="chrome", headless=True)
            ctx = browser.new_context(viewport={"width": 1600, "height": 900}, reduced_motion="reduce")
            ctx.route("**/*", lambda route: route.continue_() if route.request.url.startswith(("http://127.0.0.1:", "data:")) else route.abort())
            page = ctx.new_page()
            errors = []
            page.on("pageerror", lambda err: errors.append(str(err)))
            page.goto(url+"#agent-demo", wait_until="domcontentloaded")
            page.wait_for_selector("#agent-demo.is-current", state="attached", timeout=15000)
            assert page.locator(".scene").count()==66
            assert page.locator("#fabtimize").count()==0
            assert page.locator("#agent").count()==1
            assert page.locator("#act-future").count()==1
            assert page.locator("#bmpm").count()==1
            assert page.locator("#infra-docker").count()==1
            assert page.locator("#infra-scale").count()==1
            assert page.locator("[id^='mobile-']").count()==0
            assert page.locator("#app-69").count()==1
            assert page.locator("#app-71").count()==1
            with page.expect_popup() as info:
                page.keyboard.press("g")
            popup=info.value
            popup.on("pageerror",lambda err: errors.append("prompter: "+str(err)))
            popup.wait_for_selector(".pv-prompter",state="attached",timeout=15000)
            popup.wait_for_function("(title)=>document.querySelector('.pv-cue')?.textContent.startsWith(title)",arg=cues["agent-demo"][0]["title"])
            assert popup.locator(".pv-cur").is_hidden()
            popup.keyboard.press("t")
            assert popup.locator(".pv-cur").is_visible()
            popup.keyboard.press("t")
            old_size=popup.locator(".pv-notes").evaluate("(x)=>parseFloat(getComputedStyle(x).fontSize)")
            popup.keyboard.press("+")
            assert popup.locator(".pv-notes").evaluate("(x)=>parseFloat(getComputedStyle(x).fontSize)")>old_size
            popup.keyboard.press("m")
            assert popup.locator(".pv-mirrored").count()==1
            popup.keyboard.press("m")
            print("PASS prompter window, text-only view, preview, font and mirror",flush=True)
            def jump(sid):
                pos=page.locator("#"+sid).get_attribute("data-pos")
                for digit in pos: page.keyboard.press(digit)
                page.keyboard.press("Enter")
                page.wait_for_selector("#"+sid+".is-current",state="attached")
            for sid, next_id, duration, filename in (
                ("agent-demo","act-future",169.77,"fab-agent-ai.mp4"),
                ("fabtimize-demo","result",70.93,"fab-timize.mp4"),
            ):
                jump(sid)
                scene=page.locator("#"+sid)
                video=scene.locator("video")
                assert video.locator("source").get_attribute("src")=="assets/video/"+filename
                page.wait_for_function("(id)=>document.querySelector('#'+id+' video').readyState>=1",arg=sid,timeout=30000)
                assert abs(video.evaluate("(v)=>v.duration")-duration)<.5
                assert video.evaluate("(v)=>v.videoWidth>1800 && v.videoHeight>800 && v.muted")
                def expect_cue(i):
                    c=cues[sid][i]
                    page.wait_for_function("([id,i,title])=>{const f=document.querySelector('#'+id);return f.querySelector('[data-demo-title]').textContent===title&&f.querySelector('[data-demo-chapter=\"'+i+'\"]').getAttribute('aria-current')==='true';}",arg=[sid,i,c["title"]],timeout=15000)
                    popup.wait_for_function("(title)=>document.querySelector('.pv-cue')?.textContent.startsWith(title)",arg=c["title"],timeout=15000)
                    assert c["note"].splitlines()[0] in popup.locator(".pv-notes").inner_text()
                    if c["at"]>=0: page.wait_for_function("([id,t])=>Math.abs(document.querySelector('#'+id+' video').currentTime-t)<.8",arg=[sid,c["at"]],timeout=15000)
                # Step from the beginning using remote control in the prompter.
                expect_cue(0)
                popup.keyboard.press("ArrowRight")
                expect_cue(1)
                assert video.evaluate("(v)=>v.paused")
                popup.keyboard.press("ArrowLeft")
                expect_cue(0)
                if sid=="fabtimize-demo":
                    assert scene.locator("[data-demo-intro]").is_visible()
                    page.keyboard.press("ArrowRight")
                    expect_cue(1)
                    assert scene.locator("[data-demo-intro]").is_hidden()
                page.keyboard.press("v")
                page.wait_for_function("(id)=>{const v=document.querySelector('#'+id+' video');return !v.paused && v.currentTime>.25 && v.readyState>=2;}",arg=sid,timeout=20000)
                page.keyboard.press("v")
                assert video.evaluate("(v)=>v.paused")
                page.keyboard.press("r")
                expect_cue(0 if sid=="agent-demo" else 1)
                # All chapter buttons seek to the original video frame and update notes.
                for i,c in enumerate(cues[sid]):
                    scene.locator(f'[data-demo-chapter="{i}"]').click()
                    expect_cue(i)
                    assert video.evaluate("(v)=>v.paused")
                    if c["box"]:
                        page.wait_for_function("(id)=>document.querySelector('#'+id+' [data-demo-frame]').dataset.focusState==='verified-frame'",arg=sid,timeout=15000)
                    check_layout(page,sid,c,focus=bool(c["box"]))
                    # Capture every selected frame for review.
                    scene.locator(".stage").screenshot(path=str(REPORT / (sid+"-"+str(i).zfill(2)+".png")))
                zoom=scene.locator('[data-demo-action="zoom"]')
                page.keyboard.press("z")
                assert zoom.get_attribute("aria-pressed")=="false"
                assert scene.locator("[data-demo-highlight]").is_hidden()
                page.keyboard.press("z")
                assert zoom.get_attribute("aria-pressed")=="true"
                check_layout(page,sid,cues[sid][-1],focus=True)
                # Ensure playback advances cue and prompter automatically.
                target=next(i for i,c in enumerate(cues[sid]) if c["at"]>0)
                scene.locator(f'[data-demo-chapter="{target-1}"]').click()
                video.evaluate("(v)=>{v.currentTime="+str(cues[sid][target]["at"]-.3)+";}")
                page.keyboard.press("v")
                popup.wait_for_function("(t)=>document.querySelector('.pv-cue')?.textContent.startsWith(t)",arg=cues[sid][target]["title"],timeout=15000)
                # Continuous playback remains unzoomed, including when the cue changes.
                check_layout(page, sid, cues[sid][target], focus=False)
                page.wait_for_function("([id,t])=>document.querySelector('#'+id+' video').currentTime>t+1.0",arg=[sid,cues[sid][target]["at"]],timeout=15000)
                page.keyboard.press("v")
                assert video.evaluate("(v)=>v.paused")
                # Safe bands: never overlap the actual video with text, dots or controls.
                check_layout(page, sid, cues[sid][target], focus=False)
                # Next scene bypass and previous enters last chapter.
                page.keyboard.press("v")
                popup.keyboard.press("Shift+ArrowRight")
                page.wait_for_selector("#"+next_id+".is-current",state="attached")
                assert video.evaluate("(v)=>v.paused")
                page.keyboard.press("PageUp")
                page.wait_for_selector("#"+sid+".is-current",state="attached")
                expect_cue(len(cues[sid])-1)
                print(f"PASS {sid}: real frames, {len(cues[sid])} chapters, focus, playback, remote prompter sync, navigation",flush=True)
            # Revisit all 21 stages at two additional audience viewport sizes.
            for width,height in [(1280,720),(1920,1080)]:
                page.set_viewport_size({"width":width,"height":height})
                for sid in cues:
                    jump(sid)
                    scene=page.locator("#"+sid)
                    for i,c in enumerate(cues[sid]):
                        scene.locator(f'[data-demo-chapter="{i}"]').click()
                        page.wait_for_function("([id,t])=>{const v=document.querySelector('#'+id+' video');return !v.seeking&&Math.abs(v.currentTime-Math.max(0,t))<.3;}",arg=[sid,c["at"]],timeout=15000)
                        if c["box"]:
                            page.wait_for_function("(id)=>document.querySelector('#'+id+' [data-demo-frame]').dataset.focusState==='verified-frame'",arg=sid,timeout=15000)
                        check_layout(page,sid,c,focus=bool(c["box"]))
                print(f"PASS all {sum(len(c) for c in cues.values())} cue layouts at {width}x{height}",flush=True)
            page.set_viewport_size({"width":1600,"height":900})
            audit_team(page,jump)
            page.keyboard.press("p")
            assert not page.locator("body").evaluate("(b)=>b.classList.contains('present')")
            assert not errors, f"JS errors: {errors}"
            browser.close()
    finally:
        server.shutdown()
        server.server_close()
    print("PASS: guided demo and prompter acceptance",flush=True)

if __name__=="__main__":
    main()
