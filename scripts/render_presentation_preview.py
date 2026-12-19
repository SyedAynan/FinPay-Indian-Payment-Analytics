"""Render Animated Presentation.html into a looping animated-WebP README banner.

Drives the unmodified presentation in headless Chrome via the DevTools Protocol:
holds its opening hero screen, presses its Start button, disables its internal
autoplay (runtime only), switches scenes with `window.GO(i)` on a fixed schedule
and records the WebGL canvas with canvas.captureStream() + MediaRecorder.
ffmpeg then transcodes the recording to a smooth, full-colour animated WebP
(no 256-colour GIF palette, no dropped-frame stutter).

The source HTML is never edited.

Requirements:
    pip install websocket-client
    ffmpeg on PATH (libwebp_anim encoder)

Usage:
    .venv\\Scripts\\python.exe scripts\\render_presentation_preview.py
    .venv\\Scripts\\python.exe scripts\\render_presentation_preview.py --from-webm capture.webm --fps 12
"""

from __future__ import annotations

import argparse
import base64
import functools
import glob
import http.server
import json
import os
import shutil
import subprocess
import tempfile
import threading
import time
import urllib.request
from pathlib import Path

import websocket

ROOT = Path(__file__).resolve().parent.parent
HTML_NAME = "Animated Presentation.html"
DEFAULT_OUT = ROOT / "docs" / "assets" / "animated-presentation.webp"
CHROME_CANDIDATES = (
    r"C:\Program Files\Google\Chrome\Application\chrome.exe",
    r"C:\Program Files (x86)\Google\Chrome\Application\chrome.exe",
)
# Story scenes (0-based indexes into the presentation's H array):
# Hook -> FastAPI -> SQL INSERT -> Bank/NPCI -> SQL UPDATE -> DBeaver -> Power BI -> Journey
DEFAULT_SCENES = "0,1,3,4,5,6,7,8"


def find_ffmpeg() -> str:
    found = shutil.which("ffmpeg")
    if found:
        return found
    local = os.environ.get("LOCALAPPDATA", r"C:\Users\Default\AppData\Local")
    pattern = os.path.join(local, "Microsoft", "WinGet", "Packages", "Gyan.FFmpeg*", "**", "bin", "ffmpeg.exe")
    matches = glob.glob(pattern, recursive=True)
    if matches:
        return matches[0]
    for candidate in (r"C:\ffmpeg\bin\ffmpeg.exe", r"C:\Program Files\ffmpeg\bin\ffmpeg.exe"):
        if Path(candidate).is_file():
            return candidate
    raise SystemExit("ffmpeg not found; install it or add it to PATH.")


def start_static_server() -> tuple[http.server.ThreadingHTTPServer, int]:
    class QuietHandler(http.server.SimpleHTTPRequestHandler):
        def log_message(self, *args) -> None:  # keep recorder output clean
            pass

    handler = functools.partial(QuietHandler, directory=str(ROOT))
    server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), handler)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    return server, server.server_address[1]


def find_chrome() -> str:
    for candidate in CHROME_CANDIDATES:
        if Path(candidate).is_file():
            return candidate
    found = shutil.which("chrome") or shutil.which("google-chrome")
    if not found:
        raise SystemExit("Chrome not found; edit CHROME_CANDIDATES in this script.")
    return found


def wait_for_devtools(port: int, timeout: float = 30.0) -> str:
    deadline = time.time() + timeout
    while time.time() < deadline:
        try:
            with urllib.request.urlopen(f"http://127.0.0.1:{port}/json/version", timeout=2) as resp:
                info = json.loads(resp.read().decode("utf-8"))
            return info["webSocketDebuggerUrl"]
        except Exception:
            time.sleep(0.25)
    raise SystemExit("Chrome DevTools endpoint did not come up.")


class CDP:
    def __init__(self, ws_url: str) -> None:
        self.ws = websocket.create_connection(ws_url, timeout=30)
        self.ws.settimeout(0.05)
        self._id = 0

    def send(self, method: str, params: dict | None = None, session_id: str | None = None) -> int:
        self._id += 1
        msg = {"id": self._id, "method": method, "params": params or {}}
        if session_id:
            msg["sessionId"] = session_id
        self.ws.send(json.dumps(msg))
        return self._id

    def call(self, method: str, params: dict | None = None, session_id: str | None = None):
        call_id = self.send(method, params, session_id)
        while True:
            try:
                msg = json.loads(self.ws.recv())
            except websocket.WebSocketTimeoutException:
                continue
            if msg.get("id") == call_id:
                if "error" in msg:
                    raise RuntimeError(f"{method} failed: {msg['error']}")
                return msg.get("result")

    def eval(self, expression: str, session_id: str | None = None, await_promise: bool = False):
        params = {"expression": expression, "returnByValue": True}
        if await_promise:
            params["awaitPromise"] = True
        res = self.call("Runtime.evaluate", params, session_id)
        if "exceptionDetails" in res.get("result", {}):
            raise RuntimeError(f"page eval failed: {res['result']['exceptionDetails']}")
        return res.get("result", {}).get("value")


START_RECORDER_JS = """(function(){
  var cv = document.querySelector('canvas');
  if (!cv) return 'no-canvas';
  var rec = { out: [], chain: Promise.resolve(), stopped: false };
  window.__rec = rec;
  var stream = cv.captureStream(30);
  var types = ['video/webm;codecs=vp9', 'video/webm;codecs=vp8', 'video/webm'];
  var mime = '';
  for (var i = 0; i < types.length; i++) { if (MediaRecorder.isTypeSupported(types[i])) { mime = types[i]; break; } }
  var mr = new MediaRecorder(stream, { mimeType: mime, videoBitsPerSecond: 6000000 });
  mr.ondataavailable = function(e){
    if (!e.data || !e.data.size) return;
    rec.chain = rec.chain.then(function(){
      return new Promise(function(res){
        var fr = new FileReader();
        fr.onload = function(){ rec.out.push(String(fr.result).split(',')[1]); res(); };
        fr.readAsDataURL(e.data);
      });
    });
  };
  mr.onstop = function(){ rec.stopped = true; };
  mr.start(1000);
  rec.mr = mr;
  return mime;
})()"""


def drain_chunks(cdp: CDP, session: str, data: bytearray) -> None:
    chunks = cdp.eval(
        "window.__rec.chain.then(function(){ var a = window.__rec.out; window.__rec.out = []; return a; })",
        session,
        await_promise=True,
    )
    for b64 in chunks or []:
        data.extend(base64.b64decode(b64))


def record_video(
    html_url: str,
    scenes: list[int],
    scene_seconds: float,
    warmup: float,
    hero_ms: int,
) -> bytes:
    """Drive the unmodified presentation through CDP and record the canvas as WebM."""
    chrome = find_chrome()
    profile = tempfile.mkdtemp(prefix="finpay-ap-chrome-")
    port = 9333
    proc = subprocess.Popen(
        [
            chrome,
            "--headless=new",
            "--disable-gpu",
            "--hide-scrollbars",
            "--no-first-run",
            "--no-default-browser-check",
            "--remote-allow-origins=*",
            f"--remote-debugging-port={port}",
            f"--user-data-dir={profile}",
            "--window-size=1280,720",
            "about:blank",
        ],
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )
    timings: list[tuple[float, float | str]] = []
    try:
        browser_ws = wait_for_devtools(port)
        cdp = CDP(browser_ws)
        target = cdp.call("Target.createTarget", {"url": "about:blank"})["targetId"]
        session = cdp.call("Target.attachToTarget", {"targetId": target, "flatten": True})["sessionId"]
        cdp.call("Page.enable", {}, session)
        cdp.call("Runtime.enable", {}, session)
        cdp.call(
            "Emulation.setDeviceMetricsOverride",
            {"width": 1280, "height": 720, "deviceScaleFactor": 1, "mobile": False},
            session,
        )
        cdp.call("Page.navigate", {"url": html_url}, session)

        # Wait until the 3D scene has initialised (window.GO is exposed at the end of init()).
        deadline = time.time() + 30
        while time.time() < deadline:
            if cdp.eval("typeof window.GO === 'function' && !document.getElementById('ld')", session) is True:
                break
            time.sleep(0.2)
        else:
            raise SystemExit("Presentation did not initialise in time.")
        time.sleep(warmup)

        has_hero = bool(cdp.eval("!!document.getElementById('b_go')", session))
        mime = cdp.eval(START_RECORDER_JS, session)
        if mime in (None, "", "no-canvas"):
            raise SystemExit(f"Could not start MediaRecorder on canvas: {mime}")
        print(f"Recording canvas via MediaRecorder ({mime})...")

        data = bytearray()
        t0 = time.time()
        hero_end = t0 + hero_ms / 1000.0 if has_hero else t0
        schedule: list[tuple[float, int]] = [
            (hero_end + idx * scene_seconds, scene) for idx, scene in enumerate(scenes)
        ]
        end_at = hero_end + len(scenes) * scene_seconds
        started_presentation = not has_hero
        current_scene = scenes[0] if has_hero else None
        next_drain = t0 + 1.5

        while True:
            now = time.time()
            if has_hero and not started_presentation and now >= hero_end:
                cdp.eval(
                    "(function(){var g=document.getElementById('b_go');if(g)g.click();"
                    "setTimeout(function(){var a=document.getElementById('b_a');"
                    "if(a&&a.getAttribute('aria-pressed')==='false')a.click();},350);return true;})()",
                    session,
                )
                timings.append((round(now - t0, 2), "hero->start"))
                started_presentation = True
                current_scene = scenes[0] if scenes else None
                schedule = [s for s in schedule if s[0] > now]

            if started_presentation:
                due = [s for s in schedule if s[0] <= now]
                if due:
                    scene = due[-1][1]
                    if scene != current_scene:
                        cdp.eval(f"window.GO({scene})", session)
                        timings.append((round(now - t0, 2), scene))
                        current_scene = scene
                    schedule = [s for s in schedule if s[0] > now]

            if now >= end_at:
                break
            if now >= next_drain:
                drain_chunks(cdp, session, data)
                next_drain = now + 1.5
            time.sleep(min(0.05, max(0.0, end_at - now)))

        # stop MediaRecorder, wait for the final blob chunks, then drain the rest
        cdp.eval(
            "new Promise(function(res){ window.__rec.mr.onstop = function(){ window.__rec.stopped = true; res(true); }; "
            "window.__rec.mr.stop(); })",
            session,
            await_promise=True,
        )
        time.sleep(0.3)
        drain_chunks(cdp, session, data)
        print(f"Recorded {len(data) / 1024 / 1024:.1f} MB WebM; timeline: {timings}")
        return bytes(data)
    finally:
        proc.terminate()
        try:
            proc.wait(timeout=10)
        except Exception:
            proc.kill()
        shutil.rmtree(profile, ignore_errors=True)


def encode_webp(webm_path: Path, out_path: Path, width: int, height: int, fps: int, quality: int) -> None:
    ffmpeg = find_ffmpeg()
    out_path.parent.mkdir(parents=True, exist_ok=True)
    cmd = [
        ffmpeg,
        "-y",
        "-hide_banner",
        "-loglevel",
        "error",
        "-i",
        str(webm_path),
        "-c:v",
        "libwebp",
        "-loop",
        "0",
        "-q:v",
        str(quality),
        "-vf",
        f"fps={fps},scale={width}:{height}:flags=lanczos",
        "-preset",
        "picture",
        str(out_path),
    ]
    res = subprocess.run(cmd, capture_output=True, text=True)
    if res.returncode != 0:
        raise SystemExit(f"ffmpeg failed ({res.returncode}): {res.stderr.strip()[:600]}")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--scenes", default=DEFAULT_SCENES, help="comma-separated scene indexes (default %(default)s)")
    parser.add_argument("--scene-seconds", type=float, default=5.0)
    parser.add_argument("--warmup", type=float, default=1.2)
    parser.add_argument("--hero-ms", type=int, default=2500, help="hold the presentation's own hero screen for N ms (0 = skip)")
    parser.add_argument("--fps", type=int, default=10, help="WebP playback frame rate")
    parser.add_argument("--width", type=int, default=800)
    parser.add_argument("--height", type=int, default=450)
    parser.add_argument("--quality", type=int, default=72, help="WebP q (0-100)")
    parser.add_argument("--out", type=Path, default=DEFAULT_OUT)
    parser.add_argument("--keep-webm", type=Path, default=None, help="also save the intermediate WebM recording")
    parser.add_argument("--from-webm", type=Path, default=None, help="re-encode an existing recording instead of re-recording")
    args = parser.parse_args()
    args.out = args.out if args.out.is_absolute() else (ROOT / args.out)

    if args.from_webm is not None:
        webm_path = args.from_webm
        temp_dir = None
    else:
        html_path = ROOT / HTML_NAME
        if not html_path.is_file():
            raise SystemExit(f"Missing presentation file: {html_path}")
        scenes = [int(s.strip()) for s in args.scenes.split(",") if s.strip()]
        server, port = start_static_server()
        try:
            url = f"http://127.0.0.1:{port}/{HTML_NAME.replace(' ', '%20')}"
            webm_bytes = record_video(url, scenes, args.scene_seconds, args.warmup, args.hero_ms)
        finally:
            server.shutdown()
        temp_dir = tempfile.mkdtemp(prefix="finpay-webm-")
        webm_path = args.keep_webm if args.keep_webm is not None else Path(temp_dir) / "capture.webm"
        webm_path.parent.mkdir(parents=True, exist_ok=True)
        webm_path.write_bytes(webm_bytes)

    try:
        encode_webp(webm_path, args.out, args.width, args.height, args.fps, args.quality)
    finally:
        if temp_dir is not None:
            shutil.rmtree(temp_dir, ignore_errors=True)

    size_kb = args.out.stat().st_size / 1024
    print(f"Wrote {args.out.relative_to(ROOT)} ({size_kb:.0f} KB, {args.width}x{args.height}, {args.fps} fps, q={args.quality})")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
