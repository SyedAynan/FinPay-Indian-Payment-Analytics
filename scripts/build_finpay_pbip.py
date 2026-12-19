"""Build FinPay_Dashboard.pbip (1648x928 Light-Mode Enterprise FinTech, DirectQuery + 10s APR)."""

from __future__ import annotations

import shutil
import sys
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent.parent
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from scripts.pbip import (  # noqa: E402
    MODEL_DIR,
    PBIP_DIR,
    REPORT_DIR,
    THEME_FILENAME,
    _page_json,
    write_json,
    write_svg_assets,
    write_theme_and_report_files,
    write_tmdl,
)
from scripts.pbip.pages_p1_p2 import build_page_1, build_page_2  # noqa: E402
from scripts.pbip.pages_p3_p4_p5 import build_page_3, build_page_4, build_page_5  # noqa: E402


def write_pbir() -> None:
    """Clean stale PBIR pages/resources and generate report.json, pages.json, and all 5 pages."""
    def_dir = REPORT_DIR / "definition"
    pages_dir = def_dir / "pages"
    if pages_dir.exists():
        shutil.rmtree(pages_dir)

    reg_dir = REPORT_DIR / "StaticResources" / "RegisteredResources"
    if reg_dir.exists():
        for stale in list(reg_dir.iterdir()):
            if stale.is_file() and stale.suffix.lower() not in {".svg", ".json"}:
                stale.unlink()

    svg_names = write_svg_assets(reg_dir)
    write_theme_and_report_files(REPORT_DIR, svg_names)

    # Extra safety: remove any leftover files in RegisteredResources not in manifest
    allowed_reg = set(svg_names) | {THEME_FILENAME}
    for entry in list(reg_dir.iterdir()):
        if entry.is_file() and entry.name not in allowed_reg:
            entry.unlink()
        elif entry.is_dir():
            shutil.rmtree(entry)

    pages = [
        build_page_1(),
        build_page_2(),
        build_page_3(),
        build_page_4(),
        build_page_5(),
    ]

    write_json(
        pages_dir / "pages.json",
        {
            "$schema": "https://developer.microsoft.com/json-schemas/fabric/item/report/definition/pagesMetadata/1.0.0/schema.json",
            "pageOrder": [p[0] for p in pages],
            "activePageName": pages[0][0],
        },
    )

    for pid, display_name, visuals in pages:
        pdir = pages_dir / pid
        write_json(pdir / "page.json", _page_json(pid, display_name))
        for visual in visuals:
            write_json(pdir / "visuals" / visual["name"] / "visual.json", visual)


def main() -> None:
    write_tmdl(PBIP_DIR, MODEL_DIR)
    write_pbir()
    print("Generated FinPay_Dashboard.pbip (1648x928 Light-Mode Enterprise, DirectQuery + 10s APR, 5 pages).")


if __name__ == "__main__":
    main()
