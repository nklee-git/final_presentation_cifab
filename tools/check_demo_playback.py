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
            assert page.locator(".scene").count()==59
            assert page.locator("#fabtimize").count()==0
            assert page.locator("#agent").count()==1
            assert page.locator("#act-future").count()==1
            assert page.locator("#bmpm").count()==1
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
                        assert scene.locator("[data-demo-highlight]").is_visible()
                zoom=scene.locator('[data-demo-action="zoom"]')
                page.keyboard.press("z")
                assert zoom.get_attribute("aria-pressed")=="false"
                assert scene.locator("[data-demo-highlight]").is_hidden()
                page.keyboard.press("z")
                assert zoom.get_attribute("aria-pressed")=="true"
                # Ensure playback advances cue and prompter automatically.
                target=next(i for i,c in enumerate(cues[sid]) if c["at"]>0)
                scene.locator(f'[data-demo-chapter="{target-1}"]').click()
                video.evaluate("(v)=>{v.currentTime="+str(cues[sid][target]["at"]-.3)+";}")
                page.keyboard.press("v")
                popup.wait_for_function("(t)=>document.querySelector('.pv-cue')?.textContent.startsWith(t)",arg=cues[sid][target]["title"],timeout=15000)
                page.keyboard.press("v")
                assert video.evaluate("(v)=>v.paused")
                # Team-style stage: video covers the complete stage; floating caption and dots, no sidebar.
                bounds=scene.locator(".gd-viewport").bounding_box()
                stage=scene.locator(".stage").bounding_box()
                card=scene.locator("[data-demo-card]").bounding_box()
                assert abs(bounds["width"]-stage["width"])<2 and abs(bounds["height"]-stage["height"])<2
                assert scene.locator(".gd-rail").count()==0
                assert scene.locator(".zhead").count()==1 and scene.locator(".zscrim").count()==1
                assert scene.locator(".zsteps button").count()==len(cues[sid])
                assert card["width"]<stage["width"]*.53
                assert card["x"]>=stage["x"] and card["x"]+card["width"]<=stage["x"]+stage["width"]+2
                assert card["y"]>=stage["y"] and card["y"]+card["height"]<=stage["y"]+stage["height"]+2
                # Next scene bypass and previous enters last chapter.
                page.keyboard.press("v")
                popup.keyboard.press("Shift+ArrowRight")
                page.wait_for_selector("#"+next_id+".is-current",state="attached")
                assert video.evaluate("(v)=>v.paused")
                page.keyboard.press("PageUp")
                page.wait_for_selector("#"+sid+".is-current",state="attached")
                expect_cue(len(cues[sid])-1)
                print(f"PASS {sid}: real frames, {len(cues[sid])} chapters, focus, playback, remote prompter sync, navigation",flush=True)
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
