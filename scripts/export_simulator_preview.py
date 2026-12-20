"""Capture a clean 2x PNG preview of the live Payment Simulator for the README.

Requires the FinPay backend to be running (http://127.0.0.1:8600). Opens the simulator
in headless Chrome, waits until the KPI cards and payment table have loaded, captures
the full page at device pixel ratio 2 (no scrollbars / browser chrome) and saves an
optimized RGB PNG to docs/assets/simulator-live.png.

Usage:
    .venv\\Scripts\\python.exe scripts\\export_simulator_preview.py
    .venv\\Scripts\\python\\python.exe scripts\\export_simulator_preview.py --url http://127.0.0.1:8600/ --out docs/assets/simulator-live.png
"""

from __future__ import annotations

import argparse
import base64
import io
import math
import shutil
import subprocess
import sys
import tempfile
import time
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
from render_presentation_preview import CDP, find_chrome, wait_for_devtools  # noqa: E402

DEFAULT_URL = "http://127.0.0.1:8600/"
DEFAULT_OUT = ROOT / "docs" / "assets" / "simulator-live.png"


def capture(url: str, out_path: Path, width: int) -> None:
    port = 9357
    profile = tempfile.mkdtemp(prefix="simulator-export-")
    proc = subprocess.Popen(
        [
            find_chrome(),
            "--headless=new",
            "--disable-gpu",
            "--hide-scrollbars",
            "--no-first-run",
            "--no-default-browser-check",
            "--remote-allow-origins=*",
            f"--remote-debugging-port={port}",
            f"--user-data-dir={profile}",
            f"--window-size={width},900",
            "about:blank",
        ],
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )
    try:
        cdp = CDP(wait_for_devtools(port))
        target = cdp.call("Target.createTarget", {"url": "about:blank"})["targetId"]
        session = cdp.call("Target.attachToTarget", {"targetId": target, "flatten": True})["sessionId"]
        cdp.call("Page.enable", {}, session)
        cdp.call("Runtime.enable", {}, session)
        cdp.call(
            "Emulation.setDeviceMetricsOverride",
            {"width": width, "height": 900, "deviceScaleFactor": 2, "mobile": False},
            session,
        )
        cdp.call("Page.navigate", {"url": url}, session)

        # Wait until live data has rendered (KPI values no longer "-" and table has rows).
        deadline = time.time() + 30
        while time.time() < deadline:
            ready = cdp.eval(
                "(function(){var k=document.getElementById('k_cnt');var rows=document.querySelectorAll('#tb tr').length;"
                "return !!k && k.textContent.trim() !== '-' && !k.textContent.includes('…') && rows > 0;})()",
                session,
            )
            if ready is True:
                break
            time.sleep(0.25)
        else:
            raise SystemExit("Simulator data did not load in time (is the backend + SQL Server running?).")
        time.sleep(0.8)

        content_js = """(function(){
          var maxBottom = 0;
          for (var i = 0; i < document.body.children.length; i++) {
            var el = document.body.children[i];
            if (el.tagName === 'SCRIPT') continue;
            maxBottom = Math.max(maxBottom, el.getBoundingClientRect().bottom);
          }
          return Math.ceil(maxBottom + 24);
        })()"""
        height = int(cdp.eval(content_js, session))
        cdp.call(
            "Emulation.setDeviceMetricsOverride",
            {"width": width, "height": max(height, 400), "deviceScaleFactor": 2, "mobile": False},
            session,
        )
        time.sleep(0.5)
        height = int(cdp.eval(content_js, session))
        shot = cdp.call(
            "Page.captureScreenshot",
            {"format": "png", "captureBeyondViewport": False, "fromSurface": True,
             "clip": {"x": 0, "y": 0, "width": width, "height": math.ceil(height), "scale": 1}},
            session,
        )
        raw = base64.b64decode(shot["data"])
        out_path.parent.mkdir(parents=True, exist_ok=True)
        try:
            from PIL import Image

            img = Image.open(io.BytesIO(raw)).convert("RGB")
            img.save(out_path, optimize=True)
            size = img.size
        except Exception:
            out_path.write_bytes(raw)
            size = ("raw", len(raw))
        print(f"Exported {out_path.relative_to(ROOT)} ({out_path.stat().st_size / 1024:.0f} KB, {size})")
    finally:
        proc.terminate()
        try:
            proc.wait(timeout=10)
        except Exception:
            proc.kill()
        shutil.rmtree(profile, ignore_errors=True)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--url", default=DEFAULT_URL)
    parser.add_argument("--out", type=Path, default=DEFAULT_OUT)
    parser.add_argument("--width", type=int, default=1440)
    args = parser.parse_args()
    args.out = args.out if args.out.is_absolute() else ROOT / args.out

    try:
        with urllib.request.urlopen(args.url, timeout=5) as resp:
            if resp.status >= 400:
                raise SystemExit(f"Simulator not reachable: HTTP {resp.status}")
    except Exception as exc:
        raise SystemExit(f"Simulator not reachable at {args.url}: {exc}")

    capture(args.url, args.out, args.width)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
