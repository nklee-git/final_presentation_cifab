"""Acceptance test for the built Si:FAB presentation, using real Chrome."""
from functools import partial
from http.server import ThreadingHTTPServer, SimpleHTTPRequestHandler
from pathlib import Path
from threading import Thread
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]
class Handler(SimpleHTTPRequestHandler):
    def log_message(self, *_):
        pass

def main():
    server = ThreadingHTTPServer(("127.0.0.1", 0), partial(Handler, directory=str(ROOT)))
    Thread(target=server.serve_forever, daemon=True).start()
    url = f"http://127.0.0.1:{server.server_port}/index.html"
    try:
        with sync_playwright() as pw:
            browser = pw.chromium.launch(channel="chrome", headless=True)
            page = browser.new_page(viewport={"width": 1600, "height": 900}, reduced_motion="reduce")
            errors = []
            page.on("pageerror", lambda err: errors.append(str(err)))
            # Make the check independent of external font/CDN availability.
            page.route("**/*", lambda route: route.continue_() if route.request.url.startswith(("http://127.0.0.1:", "data:")) else route.abort())
            page.goto(url, wait_until="domcontentloaded")
            page.keyboard.press("p")
            page.wait_for_selector("body.present")
            for sid, prev, next_id, duration, filename, note in (
                ("agent-demo", "agent", "act-future", 169.77, "fab-agent-ai.mp4", "Regular_Lot_7:355"),
                ("fabtimize-demo", "fabtimize", "result", 70.93, "fab-timize.mp4", "모의 실행"),
            ):
                scene = page.locator(f"#{sid}")
                pos = scene.get_attribute("data-pos")
                page.keyboard.type(pos)
                page.keyboard.press("Enter")
                page.wait_for_selector(f"#{sid}.is-current")
                video = scene.locator("video")
                button = scene.locator("[data-demo-toggle]")
                assert video.locator("source").get_attribute("src") == f"assets/video/{filename}"
                page.wait_for_function("(id) => document.querySelector('#' + id + ' video').readyState >= 1", arg=sid, timeout=30000)
                assert abs(video.evaluate("(v) => v.duration") - duration) < 0.5
                assert video.evaluate("(v) => v.videoWidth > 1000 && v.videoHeight > 700 && v.muted")
                assert video.evaluate("(v) => getComputedStyle(v).objectFit") == "contain"
                # Play, decode real frames, pause and resume using the provided button.
                button.click()
                page.wait_for_function("(id) => {const v=document.querySelector('#'+id+' video'); return !v.paused && v.currentTime > .25 && v.readyState >= 2;}", arg=sid, timeout=20000)
                button.click()
                assert video.evaluate("(v) => v.paused")
                # Seek near the end, then check the end/replay path.
                video.evaluate("(v) => {v.currentTime = v.duration - .45;}")
                button.click()
                page.wait_for_function("(id) => document.querySelector('#'+id+' video').ended", arg=sid, timeout=10000)
                assert "다시 재생" in button.inner_text()
                button.click()
                page.wait_for_function("(id) => {const v=document.querySelector('#'+id+' video'); return !v.paused && v.currentTime < 3;}", arg=sid, timeout=10000)
                # Notes should display the scene's overridden narration.
                page.keyboard.press("n")
                assert note in page.locator(".np-body").inner_text()
                page.keyboard.press("n")
                # PageDown works even when a video was focused; leaving must pause.
                video.focus()
                page.keyboard.press("PageDown")
                page.wait_for_selector(f"#{next_id}.is-current")
                assert video.evaluate("(v) => v.paused")
                video.evaluate("(v) => v.blur()")
                page.keyboard.press("PageUp")
                page.wait_for_selector(f"#{sid}.is-current")
                page.keyboard.press("PageUp")
                page.wait_for_selector(f"#{prev}.is-current")
                print(f"PASS {sid}: metadata, decode, play, pause, replay, notes, navigation")
            page.keyboard.press("p")
            assert not page.locator("body").evaluate("(b) => b.classList.contains('present')")
            assert not errors, f"JavaScript errors: {errors}"
            browser.close()
    finally:
        server.shutdown()
        server.server_close()
    print("PASS: Chrome presentation acceptance")

if __name__ == "__main__":
    main()
