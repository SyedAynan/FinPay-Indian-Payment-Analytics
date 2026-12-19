"""Render Animated Presentation.html into a looping GIF banner for the README.

Drives the page in headless Chrome via the DevTools Protocol: switches scenes with
`window.GO(i)` on a fixed schedule, records a screencast, resamples to a constant
frame rate and writes docs/assets/animated-presentation.gif.

Optional dev dependencies (not required by the app):
    pip install pillow websocket-client

Usage:
    .venv\\Scripts\\python.exe scripts\\render_presentation_preview.py
"""

from __future__ import annotations

import argparse
import base64
import functools
import http.server
import io
import json
import shutil
import subprocess
import tempfile
import threading
import time
import urllib.request
from pathlib import Path

import websocket
from PIL import Image

ROOT = Path(__file__).resolve().parent.parent
HTML_NAME = "Animated Presentation.html"
DEFAULT_OUT = ROOT / "docs" / "assets" / "animated-presentation.gif"
CHROME_CANDIDATES = (
    r"C:\Program Files\Google\Chrome\Application\chrome.exe",
    r"C:\Program Files (x86)\Google\Chrome\Application\chrome.exe",
)
# Main story scenes (0-based indexes into the presentation's H array):
# Hook -> FastAPI -> SQL INSERT -> Bank/NPCI -> SQL UPDATE -> DBeaver -> Power BI -> Journey
DEFAULT_SCENES = "0,1,3,4,5,6,7,8"


def start_static_server() -> tuple[http.server.ThreadingHTTPServer, int]:
    handler = functools.partial(http.server.SimpleHTTPRequestHandler, directory=str(ROOT))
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


def record_frames(html_url: str, scenes: list[int], scene_seconds: float, warmup: float) -> list[tuple[float, bytes]]:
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
    timings: list[tuple[float, float]] = []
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
            res = cdp.call(
                "Runtime.evaluate",
                {"expression": "typeof window.GO === 'function' && !document.getElementById('ld')", "returnByValue": True},
                session,
            )
            if res.get("result", {}).get("value") is True:
                break
            time.sleep(0.2)
        else:
            raise SystemExit("Presentation did not initialise in time.")
        time.sleep(warmup)

        cdp.call(
            "Page.startScreencast",
            {"format": "jpeg", "quality": 88, "maxWidth": 1280, "maxHeight": 720, "everyNthFrame": 1},
            session,
        )

        frames: list[tuple[float, bytes]] = []
        t0 = time.time()
        total = len(scenes) * scene_seconds
        schedule = [(idx * scene_seconds, scene) for idx, scene in enumerate(scenes)]
        current_scene = None
        while True:
            now = time.time() - t0
            if now >= total + 0.4:
                break
            # trigger scheduled scene switches
            due = [s for s in schedule if s[0] <= now]
            if due:
                scene = due[-1][1]
                if scene != current_scene:
                    cdp.send(
                        "Runtime.evaluate",
                        {"expression": f"window.GO({scene})", "returnByValue": True},
                        session,
                    )
                    timings.append((round(now, 2), scene))
                    current_scene = scene
                schedule = [s for s in schedule if s[0] > now]
            try:
                msg = json.loads(cdp.ws.recv())
            except websocket.WebSocketTimeoutException:
                continue
            if msg.get("method") == "Page.screencastFrame":
                params = msg["params"]
                frames.append((time.time() - t0, base64.b64decode(params["data"])))
                cdp.send("Page.screencastFrameAck", {"sessionId": params["sessionId"]}, session)
            elif msg.get("method") == "Runtime.exceptionThrown":
                print("Page exception:", msg["params"].get("exceptionDetails", {}).get("text"))

        cdp.send("Page.stopScreencast", {}, session)
        print(f"Recorded {len(frames)} screencast frames; scene switches: {timings}")
        return frames
    finally:
        proc.terminate()
        try:
            proc.wait(timeout=10)
        except Exception:
            proc.kill()
        shutil.rmtree(profile, ignore_errors=True)


def build_gif(frames: list[tuple[float, bytes]], out_path: Path, fps: int, width: int, height: int, colors: int) -> None:
    total = frames[-1][0]
    step = 1.0 / fps
    ticks = [i * step for i in range(int(total / step) + 1)]
    picked: list[Image.Image] = []
    for tick in ticks:
        # nearest recorded frame to this tick
        best = min(frames, key=lambda f: abs(f[0] - tick))
        img = Image.open(io.BytesIO(best[1])).convert("RGB")
        if img.size != (width, height):
            img = img.resize((width, height), Image.Resampling.LANCZOS)
        picked.append(img)

    # One shared palette built from a montage of sampled frames keeps the GIF small
    # and avoids noisy per-frame palettes on the flat-shaded 3D scene.
    sample_step = max(1, len(picked) // 12)
    samples = picked[::sample_step][:12]
    tile_w, tile_h = 200, 112
    montage = Image.new("RGB", (tile_w * 4, tile_h * 3), (248, 250, 252))
    for idx, img in enumerate(samples):
        montage.paste(img.resize((tile_w, tile_h), Image.Resampling.LANCZOS), ((idx % 4) * tile_w, (idx // 4) * tile_h))
    palette_img = montage.quantize(colors=colors, method=Image.Quantize.MEDIANCUT, dither=Image.Dither.NONE)
    out_frames = [img.quantize(palette=palette_img, dither=Image.Dither.NONE) for img in picked]

    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_frames[0].save(
        out_path,
        save_all=True,
        append_images=out_frames[1:],
        duration=int(round(1000 / fps)),
        loop=0,
        optimize=True,
        disposal=2,
    )


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--scenes", default=DEFAULT_SCENES, help="comma-separated scene indexes (default %(default)s)")
    parser.add_argument("--scene-seconds", type=float, default=1.5)
    parser.add_argument("--warmup", type=float, default=1.2)
    parser.add_argument("--fps", type=int, default=6)
    parser.add_argument("--width", type=int, default=800)
    parser.add_argument("--height", type=int, default=450)
    parser.add_argument("--colors", type=int, default=64)
    parser.add_argument("--out", type=Path, default=DEFAULT_OUT)
    args = parser.parse_args()

    html_path = ROOT / HTML_NAME
    if not html_path.is_file():
        raise SystemExit(f"Missing presentation file: {html_path}")
    scenes = [int(s.strip()) for s in args.scenes.split(",") if s.strip()]

    server, port = start_static_server()
    try:
        url = f"http://127.0.0.1:{port}/{HTML_NAME.replace(' ', '%20')}?autoplay=0"
        frames = record_frames(url, scenes, args.scene_seconds, args.warmup)
    finally:
        server.shutdown()
    if not frames:
        raise SystemExit("No frames were captured.")

    build_gif(frames, args.out, args.fps, args.width, args.height, args.colors)
    size_kb = args.out.stat().st_size / 1024
    print(f"Wrote {args.out.relative_to(ROOT)} ({size_kb:.0f} KB, {args.fps} fps, {args.width}x{args.height})")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
