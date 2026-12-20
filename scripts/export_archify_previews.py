"""Export clean PNG previews of the interactive Archify diagrams for the README.

Uses each viewer's own "Export → PNG" action (light theme) in headless Chrome, so the
output is the canonical diagram image — no toolbar, zoom bar, node outline, source
beacons or screenshot cropping involved.

Usage:
    .venv\\Scripts\\python.exe scripts\\export_archify_previews.py
    .venv\\Scripts\\python.exe scripts\\export_archify_previews.py --only sequence
"""

from __future__ import annotations

import argparse
import json
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
from render_presentation_preview import CDP, find_chrome, start_static_server, wait_for_devtools  # noqa: E402

DIAGRAMS = (
    {
        "name": "architecture",
        "html": ".archify/architecture-finpay-system-overview-20261219-104031/finpay-system-overview.html",
        "out": "docs/assets/architecture-diagram.png",
    },
    {
        "name": "sequence",
        "html": ".archify/sequence-finpay-payment-journey-20261207-073800/finpay-payment-journey.html",
        "out": "docs/assets/payment-journey-sequence.png",
    },
)


def export_png(html_url: str, out_path: Path, theme: str = "light") -> None:
    port = 9349
    profile = tempfile.mkdtemp(prefix="archify-export-")
    download_dir = Path(tempfile.mkdtemp(prefix="archify-download-"))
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
            "--window-size=1600,1000",
            "about:blank",
        ],
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )
    try:
        cdp = CDP(wait_for_devtools(port))
        cdp.call("Browser.setDownloadBehavior", {"behavior": "allow", "downloadPath": str(download_dir), "eventsEnabled": True})
        target = cdp.call("Target.createTarget", {"url": "about:blank"})["targetId"]
        session = cdp.call("Target.attachToTarget", {"targetId": target, "flatten": True})["sessionId"]
        cdp.call("Page.enable", {}, session)
        cdp.call("Runtime.enable", {}, session)
        cdp.call(
            "Emulation.setDeviceMetricsOverride",
            {"width": 1600, "height": 1000, "deviceScaleFactor": 2, "mobile": False},
            session,
        )
        cdp.call("Page.navigate", {"url": html_url}, session)
        time.sleep(2.5)

        if theme == "light":
            current = cdp.eval("document.documentElement.getAttribute('data-theme')", session)
            if current == "dark":
                cdp.eval("(function(){var b=document.getElementById('btn-theme');if(b)b.click();return true;})()", session)
                time.sleep(0.6)

        cdp.eval("(function(){var b=document.getElementById('btn-export');if(b)b.click();return true;})()", session)
        time.sleep(0.4)
        clicked = cdp.eval(
            "(function(){var b=document.querySelector('#export-menu button[data-format=\"png\"]');"
            "if(!b)return 'missing';b.click();return 'ok';})()",
            session,
        )
        if clicked != "ok":
            raise SystemExit(f"PNG export button not available: {clicked}")

        downloaded: Path | None = None
        deadline = time.time() + 25
        while time.time() < deadline:
            files = [p for p in download_dir.glob("*.png") if p.is_file() and p.stat().st_size > 0]
            if files:
                downloaded = max(files, key=lambda p: p.stat().st_mtime)
                break
            time.sleep(0.3)
        if downloaded is None:
            raise SystemExit("Export download timed out.")

        out_path.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(downloaded, out_path)
        print(f"Exported {out_path.relative_to(ROOT)} ({out_path.stat().st_size / 1024:.0f} KB, from {downloaded.name})")
    finally:
        proc.terminate()
        try:
            proc.wait(timeout=10)
        except Exception:
            proc.kill()
        shutil.rmtree(profile, ignore_errors=True)
        shutil.rmtree(download_dir, ignore_errors=True)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--only", choices=("architecture", "sequence"), default=None)
    parser.add_argument("--theme", choices=("light", "dark"), default="light")
    args = parser.parse_args()

    server, port = start_static_server()
    try:
        for item in DIAGRAMS:
            if args.only and args.only != item["name"]:
                continue
            html_path = ROOT / item["html"]
            if not html_path.is_file():
                raise SystemExit(f"Missing diagram: {html_path}")
            url = f"http://127.0.0.1:{port}/{item['html']}"
            export_png(url, ROOT / item["out"], args.theme)
    finally:
        server.shutdown()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
