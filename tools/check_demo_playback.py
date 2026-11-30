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
            page.wait_for_selector("body.present", state="attached", timeout=10000)
            for sid, prev, next_id, duration, filename, note in (
                ("agent-demo", "agent", "act-future", 169.77, "fab-agent-ai.mp4", "Regular_Lot_7:355"),
                ("fabtimize-demo", "fabtimize", "result", 70.93, "fab-timize.mp4", "모의 실행"),
            ):
                scene = page.locator(f"#{sid}")
                pos = scene.get_attribute("data-pos")
                for digit in pos:
                    page.keyboard.press(digit)
                page.keyboard.press("Enter")
                page.wait_for_selector(f"#{sid}.is-current", state="attached", timeout=10000)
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
                page.wait_for_selector(f"#{next_id}.is-current", state="attached", timeout=10000)
                assert video.evaluate("(v) => v.paused")
                video.evaluate("(v) => v.blur()")
                page.keyboard.press("PageUp")
                page.wait_for_selector(f"#{sid}.is-current", state="attached", timeout=10000)
                page.keyboard.press("PageUp")
                page.wait_for_selector(f"#{prev}.is-current", state="attached", timeout=10000)
                print(f"PASS {sid}: metadata, decode, play, pause, replay, notes, navigation", flush=True)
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
