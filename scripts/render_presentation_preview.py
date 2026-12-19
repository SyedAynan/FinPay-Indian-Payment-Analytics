"""Render Animated Presentation.html into a looping GIF banner for the README.

Drives the unmodified presentation in headless Chrome via the DevTools Protocol:
optionally holds its opening hero screen, starts the presentation, disables its
internal autoplay, switches scenes with `window.GO(i)` on a fixed schedule,
records a screencast, resamples to a constant frame rate and writes
docs/assets/animated-presentation.gif (optionally with FinPay title/outro cards).

The source HTML is never edited: all control happens through runtime JavaScript.

Optional dev dependencies (not required by the app):
    pip install pillow websocket-client

Usage:
    .venv\\Scripts\\python.exe scripts\\render_presentation_preview.py
    .venv\\Scripts\\python.exe scripts\\render_presentation_preview.py --cache-dir .tmp_frames
    .venv\\Scripts\\python.exe scripts\\render_presentation_preview.py --from-cache .tmp_frames --fps 5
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
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parent.parent
HTML_NAME = "Animated Presentation.html"
DEFAULT_OUT = ROOT / "docs" / "assets" / "animated-presentation.gif"
CHROME_CANDIDATES = (
    r"C:\Program Files\Google\Chrome\Application\chrome.exe",
    r"C:\Program Files (x86)\Google\Chrome\Application\chrome.exe",
)
FONT_BOLD = r"C:\Windows\Fonts\segoeuib.ttf"
FONT_SEMIBOLD = r"C:\Windows\Fonts\seguisb.ttf"
FONT_REGULAR = r"C:\Windows\Fonts\segoeui.ttf"
FONT_MONO_BOLD = r"C:\Windows\Fonts\consolab.ttf"
FONT_MONO = r"C:\Windows\Fonts\consola.ttf"
# Story scenes (0-based indexes into the presentation's H array):
# Hook -> FastAPI -> SQL INSERT -> Bank/NPCI -> SQL UPDATE -> DBeaver -> Power BI -> Journey
DEFAULT_SCENES = "0,1,3,4,5,6,7,8"


def _font(path: str, size: int) -> ImageFont.FreeTypeFont | ImageFont.ImageFont:
    try:
        return ImageFont.truetype(path, size)
    except Exception:
        return ImageFont.load_default()


def _dot_grid(draw: ImageDraw.ImageDraw, width: int, height: int, color: tuple[int, int, int], step: int = 22) -> None:
    for y in range(11, height, step):
        for x in range(11, width, step):
            draw.ellipse((x - 1, y - 1, x + 1, y + 1), fill=color)


def _pill(draw: ImageDraw.ImageDraw, xy: tuple[int, int], text: str, font, fill, outline, color, pad=(12, 6)) -> int:
    """Draw a tag pill with a tiny hard shadow; returns its bottom y."""
    x, y = xy
    bbox = draw.textbbox((0, 0), text, font=font)
    tw, th = bbox[2] - bbox[0], bbox[3] - bbox[1]
    w, h = tw + pad[0] * 2, th + pad[1] * 2 + 2
    draw.rounded_rectangle((x + 3, y + 3, x + w + 3, y + h + 3), radius=h // 2, fill=(203, 213, 225) if fill != (30, 41, 59) else (2, 6, 23))
    draw.rounded_rectangle((x, y, x + w, y + h), radius=h // 2, fill=fill, outline=outline, width=2)
    draw.text((x + pad[0], y + pad[1] - 1), text, font=font, fill=color)
    return y + h


def make_intro_card(width: int = 800, height: int = 450) -> Image.Image:
    img = Image.new("RGB", (width, height), (248, 250, 252))
    d = ImageDraw.Draw(img)
    _dot_grid(d, width, height, (203, 213, 225), step=24)
    pill_f = _font(FONT_MONO_BOLD, 11)
    _pill(d, (48, 42), "FINPAY · INDIAN DIGITAL PAYMENT ANALYTICS", pill_f, (219, 234, 254), (15, 23, 42), (29, 78, 216))

    h1 = _font(FONT_BOLD, 44)
    d.text((48, 88), "One UPI tap.", font=h1, fill=(15, 23, 42))
    d.text((48, 140), "Live everywhere.", font=h1, fill=(37, 99, 235))

    body = _font(FONT_REGULAR, 14)
    d.text((48, 208), "Follow Rahul Sharma's ₹2,500 UPI payment from checkout through", font=body, fill=(71, 85, 105))
    d.text((48, 228), "FastAPI, SQL Server 2022, DBeaver and Power BI.", font=body, fill=(71, 85, 105))

    cards = (
        ("01 · SIMULATOR", "FastAPI :8600", (37, 99, 235), (219, 234, 254)),
        ("02 · SQL SERVER", "FinTechOpsDB · india", (194, 65, 12), (254, 243, 199)),
        ("03 · DBEAVER", "5s Live Monitor", (109, 40, 217), (237, 233, 254)),
        ("04 · POWER BI", "DirectQuery · PT10S", (22, 163, 74), (220, 252, 231)),
    )
    card_w, card_h, gap, x0, y0 = 168, 86, 12, 48, 286
    badge_f = _font(FONT_MONO_BOLD, 10)
    cap_f = _font(FONT_SEMIBOLD, 12)
    for idx, (badge, caption, color, tint) in enumerate(cards):
        x = x0 + idx * (card_w + gap)
        d.rounded_rectangle((x + 4, y0 + 4, x + card_w + 4, y0 + card_h + 4), radius=12, fill=(203, 213, 225))
        d.rounded_rectangle((x, y0, x + card_w, y0 + card_h), radius=12, fill=(255, 255, 255), outline=(15, 23, 42), width=2)
        d.rounded_rectangle((x + 14, y0 + 16, x + card_w - 14, y0 + 42), radius=14, fill=tint)
        bb = d.textbbox((0, 0), badge, font=badge_f)
        d.text((x + (card_w - (bb[2] - bb[0])) / 2, y0 + 23), badge, font=badge_f, fill=color)
        cb = d.textbbox((0, 0), caption, font=cap_f)
        d.text((x + (card_w - (cb[2] - cb[0])) / 2, y0 + 54), caption, font=cap_f, fill=(15, 23, 42))
    return img


def make_outro_card(width: int = 800, height: int = 450) -> Image.Image:
    img = Image.new("RGB", (width, height), (15, 23, 42))
    d = ImageDraw.Draw(img)
    _dot_grid(d, width, height, (30, 41, 59), step=24)
    pill_f = _font(FONT_MONO_BOLD, 11)
    _pill(d, (48, 54), "FINPAY · INDIAN DIGITAL PAYMENT ANALYTICS", pill_f, (30, 41, 59), (59, 130, 246), (147, 197, 253))

    h1 = _font(FONT_BOLD, 40)
    d.text((48, 110), "One payment. Four layers.", font=h1, fill=(241, 245, 249))
    d.text((48, 158), "Complete visibility.", font=h1, fill=(96, 165, 250))

    chips = ("6 tables · 6 views · 2 procs", "5 DirectQuery pages · PT10S", "₹ INR end-to-end")
    chip_f = _font(FONT_SEMIBOLD, 12)
    x = 48
    for label in chips:
        bb = d.textbbox((0, 0), label, font=chip_f)
        w = (bb[2] - bb[0]) + 26
        d.rounded_rectangle((x, 236, x + w, 268), radius=16, fill=(30, 41, 59), outline=(59, 130, 246), width=1)
        d.text((x + 13, 244), label, font=chip_f, fill=(219, 234, 254))
        x += w + 10

    sub = _font(FONT_REGULAR, 14)
    d.text((48, 306), "SQL Server 2022 · FastAPI · DBeaver · Power BI · 32 pytest tests", font=sub, fill=(148, 163, 184))
    mono = _font(FONT_MONO, 12)
    d.text((48, 374), "github.com/SyedAynan/FinPay-Indian-Payment-Analytics", font=mono, fill=(96, 165, 250))
    d.line((48, 356, width - 48, 356), fill=(30, 41, 59), width=2)
    return img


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

    def eval(self, expression: str, session_id: str | None = None):
        res = self.call("Runtime.evaluate", {"expression": expression, "returnByValue": True}, session_id)
        return res.get("result", {}).get("value")


def record_frames(
    html_url: str,
    scenes: list[int],
    scene_seconds: float,
    warmup: float,
    hero_ms: int,
    fps: int,
) -> list[tuple[float, bytes]]:
    """Drive the unmodified presentation through CDP and capture frames at a fixed rate.

    Frames are taken with Page.captureScreenshot at `fps` instead of screencast, because
    Chrome's screencast stops emitting frames after heavier WebGL scenes.
    """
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

        frames: list[tuple[float, bytes]] = []
        t0 = time.time()
        hero_end = t0 + hero_ms / 1000.0 if has_hero else t0
        schedule: list[tuple[float, int]] = [
            (hero_end + idx * scene_seconds, scene) for idx, scene in enumerate(scenes)
        ]
        end_at = hero_end + len(scenes) * scene_seconds
        started_presentation = not has_hero
        current_scene = scenes[0] if has_hero else None
        next_tick = 0
        frame_dt = 1.0 / fps

        while True:
            now = time.time()
            if has_hero and not started_presentation and now >= hero_end:
                # Press the presentation's own Start button, then switch its internal autoplay off
                # so the recorder owns scene timing (runtime only; the HTML file is untouched).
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

            tick_due = t0 + next_tick * frame_dt
            if now >= tick_due:
                shot = cdp.call("Page.captureScreenshot", {"format": "jpeg", "quality": 90}, session)
                if shot and shot.get("data"):
                    frames.append((time.time() - t0, base64.b64decode(shot["data"])))
                next_tick += 1
            else:
                time.sleep(min(0.01, max(0.0, tick_due - now)))

        print(f"Captured {len(frames)} frames at up to {fps} fps; timeline: {timings}")
        return frames
    finally:
        proc.terminate()
        try:
            proc.wait(timeout=10)
        except Exception:
            proc.kill()
        shutil.rmtree(profile, ignore_errors=True)


def save_cache(frames: list[tuple[float, bytes]], cache_dir: Path) -> None:
    cache_dir.mkdir(parents=True, exist_ok=True)
    times = []
    for idx, (t, data) in enumerate(frames):
        name = f"frame_{idx:04d}.jpg"
        (cache_dir / name).write_bytes(data)
        times.append([t, name])
    (cache_dir / "times.json").write_text(json.dumps(times), encoding="utf-8")
    print(f"Cached {len(frames)} frames in {cache_dir}")


def load_cache(cache_dir: Path) -> list[tuple[float, bytes]]:
    times = json.loads((cache_dir / "times.json").read_text(encoding="utf-8"))
    return [(float(t), (cache_dir / name).read_bytes()) for t, name in times]


def resample(frames: list[tuple[float, bytes]], fps: int, width: int, height: int) -> list[Image.Image]:
    total = frames[-1][0]
    step = 1.0 / fps
    ticks = [i * step for i in range(int(total / step) + 1)]
    out: list[Image.Image] = []
    for tick in ticks:
        best = min(frames, key=lambda f: abs(f[0] - tick))
        img = Image.open(io.BytesIO(best[1])).convert("RGB")
        if img.size != (width, height):
            img = img.resize((width, height), Image.Resampling.LANCZOS)
        out.append(img)
    return out


def build_gif(
    frames: list[tuple[float, bytes]],
    out_path: Path,
    fps: int,
    width: int,
    height: int,
    colors: int,
    cards: bool,
    intro_ms: int,
    outro_ms: int,
    disposal: int,
) -> None:
    picked = resample(frames, fps, width, height)
    intro = make_intro_card(width, height) if cards else None
    outro = make_outro_card(width, height) if cards else None

    # One shared palette built from a montage of sampled scene frames (+ cards).
    sample_step = max(1, len(picked) // 12)
    samples = picked[::sample_step][:12]
    tile_w, tile_h = 200, 112
    montage = Image.new("RGB", (tile_w * 4, tile_h * 3), (248, 250, 252))
    for idx, img in enumerate(samples):
        montage.paste(img.resize((tile_w, tile_h), Image.Resampling.LANCZOS), ((idx % 4) * tile_w, (idx // 4) * tile_h))
    if intro is not None and outro is not None:
        montage.paste(intro.resize((tile_w, tile_h), Image.Resampling.LANCZOS), (0, 0))
        montage.paste(outro.resize((tile_w, tile_h), Image.Resampling.LANCZOS), (tile_w, 0))
    palette_img = montage.quantize(colors=colors, method=Image.Quantize.MEDIANCUT, dither=Image.Dither.NONE)

    def quant(img: Image.Image) -> Image.Image:
        return img.quantize(palette=palette_img, dither=Image.Dither.NONE)

    frame_ms = int(round(1000 / fps))
    out_frames = [quant(img) for img in picked]
    durations = [frame_ms] * len(out_frames)
    if intro is not None and outro is not None:
        out_frames = [quant(intro)] + out_frames + [quant(outro)]
        durations = [intro_ms] + durations + [outro_ms]

    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_frames[0].save(
        out_path,
        save_all=True,
        append_images=out_frames[1:],
        duration=durations,
        loop=0,
        optimize=True,
        disposal=disposal,
    )
    total_s = sum(durations) / 1000
    print(f"Loop: {len(out_frames)} frames, {fps} fps, {total_s:.1f}s, disposal={disposal}")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--scenes", default=DEFAULT_SCENES, help="comma-separated scene indexes (default %(default)s)")
    parser.add_argument("--scene-seconds", type=float, default=5.0)
    parser.add_argument("--warmup", type=float, default=1.2)
    parser.add_argument("--hero-ms", type=int, default=2500, help="hold the presentation's own hero screen for N ms (0 = skip)")
    parser.add_argument("--fps", type=int, default=5)
    parser.add_argument("--width", type=int, default=720)
    parser.add_argument("--height", type=int, default=405)
    parser.add_argument("--colors", type=int, default=40)
    parser.add_argument("--cards", action="store_true", help="wrap the loop in FinPay intro/outro cards")
    parser.add_argument("--intro-ms", type=int, default=2500)
    parser.add_argument("--outro-ms", type=int, default=2500)
    parser.add_argument("--disposal", type=int, default=1, choices=(1, 2))
    parser.add_argument("--out", type=Path, default=DEFAULT_OUT)
    parser.add_argument("--cache-dir", type=Path, default=None, help="save raw recorded frames for later --from-cache runs")
    parser.add_argument("--from-cache", type=Path, default=None, help="reuse raw frames recorded earlier")
    args = parser.parse_args()
    args.out = args.out if args.out.is_absolute() else (ROOT / args.out)

    if args.from_cache is not None:
        frames = load_cache(args.from_cache)
    else:
        html_path = ROOT / HTML_NAME
        if not html_path.is_file():
            raise SystemExit(f"Missing presentation file: {html_path}")
        scenes = [int(s.strip()) for s in args.scenes.split(",") if s.strip()]
        server, port = start_static_server()
        try:
            url = f"http://127.0.0.1:{port}/{HTML_NAME.replace(' ', '%20')}"
            frames = record_frames(url, scenes, args.scene_seconds, args.warmup, args.hero_ms, args.fps)
        finally:
            server.shutdown()
        if args.cache_dir is not None:
            save_cache(frames, args.cache_dir)
    if not frames:
        raise SystemExit("No frames were captured.")

    build_gif(
        frames,
        args.out,
        args.fps,
        args.width,
        args.height,
        args.colors,
        cards=args.cards,
        intro_ms=args.intro_ms,
        outro_ms=args.outro_ms,
        disposal=args.disposal,
    )
    size_kb = args.out.stat().st_size / 1024
    print(f"Wrote {args.out.relative_to(ROOT)} ({size_kb:.0f} KB, {args.width}x{args.height})")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
