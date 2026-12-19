"""Enterprise Light-Mode Power BI theme and report.json manifest builders."""

from __future__ import annotations

import uuid
from pathlib import Path

from .tmdl import write_json

THEME_FILENAME = "FinPayEnterpriseLightTheme.json"

THEME: dict = {
    "name": "FinPayEnterpriseLightTheme",
    "dataColors": [
        "#2878F0",
        "#7C5DFA",
        "#16B978",
        "#F5A623",
        "#EA4561",
        "#31B9E8",
        "#102C5B",
    ],
    "background": "#F3F7FD",
    "foreground": "#102C5B",
    "tableAccent": "#2878F0",
    "visualStyles": {
        "*": {
            "*": {
                "background": [{"color": {"solid": {"color": "#FFFFFF"}}, "transparency": 0}],
                "border": [{"show": True, "color": {"solid": {"color": "#E1EAF5"}}, "radius": 10}],
                "title": [{"fontColor": {"solid": {"color": "#102C5B"}}, "fontSize": 11, "fontFamily": "Segoe UI Semibold"}],
                "labels": [{"color": {"solid": {"color": "#102C5B"}}}],
                "categoryAxis": [{"labelColor": {"solid": {"color": "#6B7A90"}}}],
                "valueAxis": [{"labelColor": {"solid": {"color": "#6B7A90"}}}],
            }
        }
    },
}


def build_report_json(svg_names: list[str]) -> dict:
    """Build PBIR report.json registering FinPayEnterpriseLightTheme.json and all SVG assets."""
    reg_items = [
        {
            "name": THEME_FILENAME,
            "path": THEME_FILENAME,
            "type": "CustomTheme",
        }
    ]
    for svg_name in sorted(svg_names):
        reg_items.append(
            {
                "name": svg_name,
                "path": svg_name,
                "type": "Image",
            }
        )
    return {
        "$schema": "https://developer.microsoft.com/json-schemas/fabric/item/report/definition/report/2.0.0/schema.json",
        "themeCollection": {
            "baseTheme": {"name": "CY24SU06", "reportVersionAtImport": "5.55", "type": "SharedResources"},
            "customTheme": {"name": THEME_FILENAME, "reportVersionAtImport": "5.55", "type": "RegisteredResources"},
        },
        "resourcePackages": [
            {
                "name": "SharedResources",
                "type": "SharedResources",
                "items": [{"name": "CY24SU06", "path": "BaseThemes/CY24SU06.json", "type": "BaseTheme"}],
            },
            {
                "name": "RegisteredResources",
                "type": "RegisteredResources",
                "items": reg_items,
            },
        ],
        "objects": {
            "outspacePane": [
                {
                    "properties": {
                        "expanded": {"expr": {"Literal": {"Value": "false"}}},
                        "visible": {"expr": {"Literal": {"Value": "false"}}},
                    }
                }
            ]
        },
        "settings": {
            "useStylableVisualContainerHeader": True,
            "filterPaneHiddenInEditMode": True,
        },
    }


def write_theme_and_report_files(report_dir: Path, svg_names: list[str]) -> None:
    """Write theme JSON, RegisteredResources cleanup, .platform, definition.pbir, version.json, and report.json."""
    def_dir = report_dir / "definition"
    reg_dir = report_dir / "StaticResources" / "RegisteredResources"
    reg_dir.mkdir(parents=True, exist_ok=True)
    for stale in reg_dir.glob("*.json"):
        if stale.name != THEME_FILENAME:
            stale.unlink()
    write_json(reg_dir / THEME_FILENAME, THEME)

    write_json(
        report_dir / ".platform",
        {
            "$schema": "https://developer.microsoft.com/json-schemas/fabric/gitIntegration/platformProperties/2.0.0/schema.json",
            "metadata": {"type": "Report", "displayName": "FinPay_Dashboard"},
            "config": {"version": "2.0", "logicalId": str(uuid.uuid5(uuid.NAMESPACE_URL, "finpay://Report/FinPay_Dashboard"))},
        },
    )
    write_json(
        report_dir / "definition.pbir",
        {
            "$schema": "https://developer.microsoft.com/json-schemas/fabric/item/report/definitionProperties/2.0.0/schema.json",
            "version": "4.0",
            "datasetReference": {"byPath": {"path": "../FinPay_Dashboard.SemanticModel"}},
        },
    )
    write_json(
        def_dir / "version.json",
        {
            "$schema": "https://developer.microsoft.com/json-schemas/fabric/item/report/definition/versionMetadata/1.0.0/schema.json",
            "version": "2.0.0",
        },
    )
    write_json(def_dir / "report.json", build_report_json(svg_names))
