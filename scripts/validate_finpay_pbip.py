"""Offline validator for FinPay_Dashboard.pbip (10s APR + DirectQuery + Schema + PBIR Wiring)."""

from __future__ import annotations

import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent / "powerbi"
EXPECTED_PAGES = ["p1_overview", "p2_txns", "p3_merch", "p4_risk", "p5_dbops"]
COMBO_CHARTS = {"p1_m1", "p2_m1", "p3_m3", "p3_b2", "p4r_m3"}
EXPECTED_TABLES = {
    "_Measures",
    "india vw_payment_details",
    "india dim_date",
    "india vw_db_ops_monitor",
    "india vw_period_options",
    "sql_ops_log",
}
EXPECTED_SIDEBAR_TARGETS = {
    "p1_overview",
    "p2_txns",
    "p3_merch",
    "p4_risk",
    "p5_dbops",
}
EXPECTED_PAGE_ACTION_TARGETS = {
    "p1_overview": {"p2_txns", "p3_merch", "p4_risk"},
    "p2_txns": {"p4_risk"},
    "p3_merch": {"p2_txns"},
    "p4_risk": {"p5_dbops"},
    "p5_dbops": set(),
}
DROPDOWN_SLICERS_BY_PAGE = {
    "p2_txns": {f"p2_s{i}" for i in range(1, 7)},
    "p4_risk": {f"p4r_s{i}" for i in range(1, 7)},
}
EXPECTED_SORT_TABLES = {
    "p1_b1": ("india vw_payment_details", "created_at", "Descending"),
    "p2_b1": ("india vw_payment_details", "created_at", "Descending"),
    "p4r_b1": ("india vw_payment_details", "created_at", "Descending"),
    "p5_t1": ("sql_ops_log", "op_id", "Descending"),
}


def _parse_column_categories(tmdl_path: Path) -> dict[str, str]:
    categories: dict[str, str] = {}
    current_col: str | None = None
    for line in tmdl_path.read_text(encoding="utf-8").splitlines():
        m_col = re.match(r"^\tcolumn\s+([^\r\n]+)$", line)
        if m_col:
            current_col = m_col.group(1).strip().strip("'")
            continue
        if re.match(r"^\t(measure|partition|hierarchy)\b", line):
            current_col = None
            continue
        if current_col is not None:
            m_cat = re.match(r"^\t\tdataCategory:\s*(\S+)\s*$", line)
            if m_cat:
                categories[current_col] = m_cat.group(1)
    return categories


def _literal_val(node: object) -> str | None:
    if isinstance(node, dict):
        return node.get("expr", {}).get("Literal", {}).get("Value")
    return None


def _parse_tmdl_schema(tables_dir: Path) -> tuple[dict[str, set[str]], dict[str, str], list[str]]:
    columns_by_entity: dict[str, set[str]] = {}
    measures: dict[str, str] = {}
    errors: list[str] = []

    found_tables: set[str] = set()
    for f in tables_dir.glob("*.tmdl"):
        txt = f.read_text(encoding="utf-8")
        if "mode: directQuery" not in txt:
            errors.append(f"{f.name} is not DirectQuery")

        tbl_name = f.stem
        found_tables.add(tbl_name)
        cols: set[str] = set()
        for m in re.finditer(r"^\tcolumn\s+([^\r\n]+)$", txt, flags=re.MULTILINE):
            cols.add(m.group(1).strip().strip("'"))
        columns_by_entity[tbl_name] = cols

        if tbl_name == "_Measures":
            for m in re.finditer(r"^\tmeasure\s+'([^']+)'\s*=\s*(.+)$", txt, flags=re.MULTILINE):
                measures[m.group(1)] = m.group(2).strip()

    missing_tables = EXPECTED_TABLES - found_tables
    if missing_tables:
        errors.append(f"Missing TMDL tables: {sorted(missing_tables)}")
    return columns_by_entity, measures, errors


def _collect_refs(obj: object, columns_by_entity: dict[str, set[str]], measures: dict[str, str], ctx: str, errors: list[str]) -> None:
    if isinstance(obj, dict):
        if "Column" in obj and isinstance(obj["Column"], dict):
            col_node = obj["Column"]
            sr = col_node.get("Expression", {}).get("SourceRef", {})
            entity = sr.get("Entity")
            prop = col_node.get("Property")
            if entity and prop:
                if entity not in columns_by_entity:
                    errors.append(f"{ctx}: unknown entity '{entity}' in Column ref")
                elif prop not in columns_by_entity[entity]:
                    errors.append(f"{ctx}: unknown column '{entity}.{prop}'")
        if "Measure" in obj and isinstance(obj["Measure"], dict):
            meas_node = obj["Measure"]
            sr = meas_node.get("Expression", {}).get("SourceRef", {})
            entity = sr.get("Entity")
            prop = meas_node.get("Property")
            if entity and prop:
                if entity != "_Measures":
                    errors.append(f"{ctx}: measure '{prop}' references unexpected entity '{entity}'")
                elif prop not in measures:
                    errors.append(f"{ctx}: unknown measure '_Measures.{prop}'")
        for v in obj.values():
            _collect_refs(v, columns_by_entity, measures, ctx, errors)
    elif isinstance(obj, list):
        for item in obj:
            _collect_refs(item, columns_by_entity, measures, ctx, errors)


def _validate_filter_config(vid: str, fc: dict, errors: list[str]) -> None:
    filters = fc.get("filters")
    if not isinstance(filters, list) or not filters:
        errors.append(f"{vid}: filterConfig.filters must be a non-empty list")
        return
    for flt in filters:
        fdef = flt.get("filter")
        if not isinstance(fdef, dict):
            errors.append(f"{vid}: filterConfig item missing 'filter' FilterDefinition")
            continue
        if fdef.get("Version") != 2:
            errors.append(f"{vid}: FilterDefinition Version must be 2")
        if not fdef.get("From"):
            errors.append(f"{vid}: FilterDefinition missing 'From'")
        where = fdef.get("Where")
        if not isinstance(where, list) or not where:
            errors.append(f"{vid}: FilterDefinition missing 'Where'")
            continue
        cond = where[0].get("Condition", {})
        if "Comparison" not in cond:
            errors.append(f"{vid}: FilterDefinition Where[0].Condition must use 'Comparison'")


def validate() -> list[str]:
    errors: list[str] = []
    pbip = ROOT / "FinPay_Dashboard.pbip"
    if not pbip.exists():
        return ["Missing FinPay_Dashboard.pbip"]
    pbip_data = json.loads(pbip.read_text(encoding="utf-8"))
    if pbip_data.get("$schema") != "https://developer.microsoft.com/json-schemas/fabric/pbip/pbipProperties/1.0.0/schema.json":
        errors.append("Invalid $schema in FinPay_Dashboard.pbip")

    # RegisteredResources theme & SVG manifest check
    reg_dir = ROOT / "FinPay_Dashboard.Report" / "StaticResources" / "RegisteredResources"
    svg_files_on_disk: set[str] = set()
    if not reg_dir.exists():
        errors.append("Missing RegisteredResources directory")
    else:
        theme_files = sorted(p.name for p in reg_dir.glob("*.json"))
        if theme_files != ["FinPayEnterpriseLightTheme.json"]:
            errors.append(f"RegisteredResources must contain only FinPayEnterpriseLightTheme.json, found {theme_files}")
        other_files = sorted(
            p.name for p in reg_dir.iterdir() if p.is_file() and p.suffix.lower() not in {".json", ".svg"}
        )
        if other_files:
            errors.append(f"Unexpected non-JSON/non-SVG files in RegisteredResources: {other_files}")
        svg_files_on_disk = {p.name for p in reg_dir.glob("*.svg")}

    report_json_path = ROOT / "FinPay_Dashboard.Report" / "definition" / "report.json"
    registered_image_names: set[str] | None = None
    if not report_json_path.exists():
        errors.append("Missing FinPay_Dashboard.Report/definition/report.json")
    else:
        report_data = json.loads(report_json_path.read_text(encoding="utf-8"))
        reg_pkg = next(
            (
                pkg
                for pkg in report_data.get("resourcePackages", [])
                if pkg.get("name") == "RegisteredResources" or pkg.get("type") == "RegisteredResources"
            ),
            None,
        )
        if not isinstance(reg_pkg, dict):
            errors.append("report.json missing RegisteredResources in resourcePackages")
        else:
            items = reg_pkg.get("items", [])
            has_theme = any(
                it.get("type") == "CustomTheme"
                and it.get("name") == "FinPayEnterpriseLightTheme.json"
                and it.get("path") == "FinPayEnterpriseLightTheme.json"
                for it in items
            )
            if not has_theme:
                errors.append("report.json RegisteredResources missing CustomTheme FinPayEnterpriseLightTheme.json")

            registered_image_names = set()
            for it in items:
                it_name = it.get("name", "")
                it_path = it.get("path", "")
                it_type = it.get("type", "")
                if reg_dir.exists() and (not it_path or not (reg_dir / it_path).exists()):
                    errors.append(
                        f"report.json RegisteredResources dangling item '{it_name}' (path='{it_path}') missing on disk"
                    )
                if it_type == "Image":
                    registered_image_names.add(it_name)
                    if it_path != it_name:
                        errors.append(f"report.json Image item '{it_name}' must have matching path '{it_name}', got '{it_path}'")

            if reg_dir.exists():
                unregistered_svgs = sorted(svg_files_on_disk - registered_image_names)
                if unregistered_svgs:
                    errors.append(f"Unregistered SVG files in RegisteredResources: {unregistered_svgs}")
                missing_svgs = sorted(registered_image_names - svg_files_on_disk)
                if missing_svgs:
                    errors.append(f"report.json registers missing SVG image(s): {missing_svgs}")

        # R1: report-level outspacePane hidden & filterPaneHiddenInEditMode
        outspace = report_data.get("objects", {}).get("outspacePane", [])
        if not isinstance(outspace, list) or not outspace:
            errors.append("report.json missing objects.outspacePane")
        else:
            op_props = outspace[0].get("properties", {}) if isinstance(outspace[0], dict) else {}
            if _literal_val(op_props.get("visible")) != "false":
                errors.append("report.json objects.outspacePane[0].properties.visible must be 'false'")
            if _literal_val(op_props.get("expanded")) != "false":
                errors.append("report.json objects.outspacePane[0].properties.expanded must be 'false'")
        if report_data.get("settings", {}).get("filterPaneHiddenInEditMode") is not True:
            errors.append("report.json settings.filterPaneHiddenInEditMode must be true")

    # Semantic model checks
    model_def = ROOT / "FinPay_Dashboard.SemanticModel" / "definition"
    expr_path = model_def / "expressions.tmdl"
    if not expr_path.exists():
        errors.append("Missing expressions.tmdl")
    else:
        expr_txt = expr_path.read_text(encoding="utf-8")
        if '"127.0.0.1,1433"' not in expr_txt or '"FinTechOpsDB"' not in expr_txt:
            errors.append("expressions.tmdl must target 127.0.0.1,1433 and FinTechOpsDB")

    rel_path = model_def / "relationships.tmdl"
    if not rel_path.exists():
        errors.append("Missing relationships.tmdl")
    else:
        rel_txt = rel_path.read_text(encoding="utf-8")
        if "'india vw_payment_details'.payment_date" not in rel_txt or "'india dim_date'.full_date" not in rel_txt:
            errors.append("relationships.tmdl missing 'india vw_payment_details'.payment_date -> 'india dim_date'.full_date")

    tables_dir = model_def / "tables"
    columns_by_entity, measures, tmdl_errs = _parse_tmdl_schema(tables_dir)
    errors.extend(tmdl_errs)

    for col in ("risk_score", "failure_reason", "is_blocked", "risk_band", "days_ago", "region_state_india"):
        if col not in columns_by_entity.get("india vw_payment_details", set()):
            errors.append(f"india vw_payment_details missing column '{col}'")
    vd_tmdl_path = tables_dir / "india vw_payment_details.tmdl"
    if vd_tmdl_path.exists():
        vd_cats = _parse_column_categories(vd_tmdl_path)
        if vd_cats.get("region_state_india") != "StateOrProvince":
            errors.append(
                f"india vw_payment_details.region_state_india must have dataCategory: StateOrProvince, got {vd_cats.get('region_state_india')}"
            )
    for col in ("period_label", "days_back", "sort_order"):
        if col not in columns_by_entity.get("india vw_period_options", set()):
            errors.append(f"india vw_period_options missing column '{col}'")

    required_measures = [
        "Selected Period Days",
        "Selected Period Label",
        "Is In Selected Period",
        "Total Payment Volume Display",
        "Transactions Growth",
        "Approval Rate Delta",
        "Risky Transaction Rate",
        "Risky Rate Delta",
        "Blocked Growth",
        "Status Color",
        "Status Bg Color",
        "Risk Score Color",
        "Risk Score Bg Color",
        "Delta Color Pending",
        "Delta Color Risky",
        "Delta Color Blocked",
        "Top Merchant Display",
        "Top Region Display",
        "State Share Bg Color",
        "Center Label Total Volume",
        "Center Label Success Rate",
        "Center Label Failure Rate",
        "Month-over-Month Growth",
        "Previous Period Failure Rate",
        "DB Connection Status",
    ]
    for mname in required_measures:
        if mname not in measures:
            errors.append(f"Missing measure '{mname}' in _Measures.tmdl")

    for mname, dax in measures.items():
        if "DATEADD" in dax.upper():
            errors.append(f"{mname} must not use DATEADD in DirectQuery")

    if "Selected Period Days" in measures and "30" not in measures["Selected Period Days"]:
        errors.append("Selected Period Days must default to 30 days (COALESCE(..., 30))")

    period_delta_measures = (
        "Month-over-Month Growth",
        "Previous Period Failure Rate",
        "Transactions Growth",
        "Approval Rate Delta",
        "Pending Rate Delta",
        "Risky Rate Delta",
        "Blocked Growth",
    )
    forbidden_wraps = (
        "[Total Payment Volume]",
        "[Failure Rate]",
        "[Failed Transactions]",
        "[Total Transactions]",
        "[Successful Transactions]",
        "[Pending Transactions]",
        "[Risky Transactions]",
        "[Fraud Attempts Blocked]",
    )
    for mname in period_delta_measures:
        if mname not in measures:
            continue
        dax = measures[mname]
        for wrapped in forbidden_wraps:
            if wrapped in dax:
                errors.append(f"{mname} must aggregate base columns directly, not wrap {wrapped}")
        if "'india vw_payment_details'[days_ago]" not in dax:
            errors.append(f"{mname} must use 'india vw_payment_details'[days_ago] window predicates")

    if "State Share Bg Color" in measures and "[State Share %]" not in measures["State Share Bg Color"]:
        errors.append("State Share Bg Color must reference [State Share %]")

    db_conn_dax = measures.get("DB Connection Status", "")
    if "'india vw_db_ops_monitor'" not in db_conn_dax:
        errors.append("DB Connection Status must query 'india vw_db_ops_monitor'")

    for mname, expected_hex in (
        ("Status Color", ["#16B978", "#2878F0", "#D97706", "#EA4561", "#6B7A90"]),
        ("Status Bg Color", ["#E8F8F1", "#EAF2FE", "#FEF3C7", "#FEE2E2", "#F3F7FD"]),
    ):
        dax = measures.get(mname, "")
        for status in ("SUCCESS", "SETTLED", "PENDING", "FAILED"):
            if f'"{status}"' not in dax:
                errors.append(f"{mname} missing status '{status}'")
        for hx in expected_hex:
            if hx not in dax:
                errors.append(f"{mname} missing hex color '{hx}'")

    for mname in ("Risk Score Color", "Risk Score Bg Color"):
        dax = measures.get(mname, "")
        blank_idx = dax.find("ISBLANK(")
        gt70_idx = dax.find(">= 70")
        gt40_idx = dax.find(">= 40")
        if blank_idx == -1 or gt70_idx == -1 or gt40_idx == -1 or not (blank_idx < gt70_idx < gt40_idx):
            errors.append(f"{mname} must check ISBLANK(...) before >= 70 and >= 40 comparisons")

    # Pages & visuals checks
    pages_dir = ROOT / "FinPay_Dashboard.Report" / "definition" / "pages"
    pages_meta = json.loads((pages_dir / "pages.json").read_text(encoding="utf-8"))
    page_order = pages_meta.get("pageOrder", [])
    if page_order != EXPECTED_PAGES:
        errors.append(f"Expected 5 pages {EXPECTED_PAGES}, got {page_order}")

    for pid in page_order:
        p = json.loads((pages_dir / pid / "page.json").read_text(encoding="utf-8"))
        if p.get("width") != 1648 or p.get("height") != 928:
            errors.append(f"{pid} dimensions must be 1648x928, got {p.get('width')}x{p.get('height')}")
        if p.get("displayOption") != "FitToPage":
            errors.append(f"{pid} displayOption must be FitToPage")
        pr = p.get("objects", {}).get("pageRefresh", [])
        if not pr or pr[0]["properties"]["show"]["expr"]["Literal"]["Value"] != "true" or pr[0]["properties"]["duration"]["expr"]["Literal"]["Value"] != "'PT10S'":
            errors.append(f"{pid} does not have PT10S (10s) APR configured")
        for op_entry in p.get("objects", {}).get("outspacePane", []):
            op_props = op_entry.get("properties", {}) if isinstance(op_entry, dict) else {}
            if "visible" in op_props or "expanded" in op_props:
                errors.append(
                    f"{pid}: page.json objects.outspacePane must not contain 'visible' or 'expanded' (invalid in page/1.5.0 schema)"
                )

        visual_files = list((pages_dir / pid / "visuals").glob("*/visual.json"))
        fg_boxes: list[tuple[str, int, int, int, int]] = []
        visuals_meta: dict[str, tuple[int, int, int, int, int, str, dict]] = {}
        sidebar_targets_found: set[str] = set()
        page_action_targets_found: set[str] = set()
        period_slicers = 0
        date_range_slicers = 0
        dropdown_slicers_found: set[str] = set()

        for vf in visual_files:
            vj = json.loads(vf.read_text(encoding="utf-8"))
            vid = vj.get("name", vf.parent.name)
            if vj.get("$schema") != "https://developer.microsoft.com/json-schemas/fabric/item/report/definition/visualContainer/1.3.0/schema.json":
                errors.append(f"{pid}/{vid}: invalid visualContainer schema")

            pos = vj.get("position", {})
            x, y, w, h = pos.get("x", -1), pos.get("y", -1), pos.get("width", -1), pos.get("height", -1)
            z = pos.get("z", -1)
            if x < 0 or y < 0 or w <= 0 or h <= 0 or x + w > 1648 or y + h > 928:
                errors.append(f"{pid}/{vid}: bounds ({x},{y},{w},{h}) exceed 1648x928")

            vis = vj.get("visual", {})
            vtype = str(vis.get("visualType", ""))
            visuals_meta[vid] = (x, y, x + w, y + h, int(z) if isinstance(z, (int, float)) else -1, vtype, vis)

            is_bg_exempt = vid.endswith("_bg") and isinstance(z, (int, float)) and z < 1000
            if not is_bg_exempt:
                fg_boxes.append((vid, x, y, x + w, y + h))

            if "filterConfig" in vis:
                errors.append(f"{pid}/{vid}: filterConfig MUST be top-level on visual.json, never inside 'visual'")
            if "filterConfig" in vj:
                _validate_filter_config(f"{pid}/{vid}", vj["filterConfig"], errors)
                _collect_refs(vj["filterConfig"], columns_by_entity, measures, f"{pid}/{vid}.filterConfig", errors)

            _collect_refs(vis.get("query", {}), columns_by_entity, measures, f"{pid}/{vid}.query", errors)
            _collect_refs(vis.get("objects", {}), columns_by_entity, measures, f"{pid}/{vid}.objects", errors)
            _collect_refs(
                vis.get("visualContainerObjects", {}),
                columns_by_entity,
                measures,
                f"{pid}/{vid}.visualContainerObjects",
                errors,
            )

            qs = vis.get("query", {}).get("queryState", {})

            # R4: No broken *_spark micro-chart artifacts; section/header *_title height >= 38
            if vid.endswith("_spark"):
                errors.append(f"{pid}/{vid}: broken *_spark micro-chart artifact must be removed")
            if vtype == "textbox" and vid.endswith("_title") and h < 38:
                errors.append(f"{pid}/{vid}: textbox height must be >= 38 to prevent vertical scrollbar, got {h}")

            # Image visual validation
            if vtype == "image":
                gen = vis.get("objects", {}).get("general", [])
                rpi = (
                    gen[0].get("properties", {}).get("imageUrl", {}).get("expr", {}).get("ResourcePackageItem")
                    if isinstance(gen, list) and gen
                    else None
                )
                if not isinstance(rpi, dict):
                    errors.append(
                        f"{pid}/{vid}: image visual missing objects.general[0].properties.imageUrl.expr.ResourcePackageItem"
                    )
                else:
                    pkg_name = rpi.get("PackageName")
                    pkg_type = rpi.get("PackageType")
                    item_name = rpi.get("ItemName")
                    if pkg_name != "RegisteredResources" or pkg_type != 1:
                        errors.append(
                            f"{pid}/{vid}: image ResourcePackageItem must use PackageName='RegisteredResources' and PackageType=1"
                        )
                    if not isinstance(item_name, str) or not item_name:
                        errors.append(f"{pid}/{vid}: image ResourcePackageItem missing ItemName")
                    else:
                        if reg_dir.exists() and not (reg_dir / item_name).exists():
                            errors.append(f"{pid}/{vid}: image ItemName '{item_name}' does not exist in RegisteredResources")
                        if registered_image_names is not None and item_name not in registered_image_names:
                            errors.append(f"{pid}/{vid}: image ItemName '{item_name}' is not registered in report.json")

            # R2: Combo chart & Cartesian/donut/map queryState role checks
            if vid in COMBO_CHARTS or vtype == "lineClusteredColumnComboChart":
                if vtype != "lineClusteredColumnComboChart":
                    errors.append(f"{pid}/{vid}: must use lineClusteredColumnComboChart, got {vtype}")
                for bad_role in ("ColumnY", "LineY"):
                    if bad_role in qs:
                        errors.append(f"{pid}/{vid}: invalid queryState role '{bad_role}'; must use 'Y' and 'Y2'")
                for role in ("Category", "Y", "Y2"):
                    if role not in qs or not qs[role].get("projections"):
                        errors.append(f"{pid}/{vid}: missing combo chart role '{role}'")
                if "y2Axis" not in vis.get("objects", {}):
                    errors.append(f"{pid}/{vid}: missing objects.y2Axis")
            elif vtype in {"lineChart", "clusteredBarChart", "clusteredColumnChart", "donutChart", "filledMap"}:
                for role in ("Category", "Y"):
                    projs = qs.get(role, {}).get("projections")
                    if not isinstance(projs, list) or not projs:
                        errors.append(f"{pid}/{vid}: {vtype} missing non-empty queryState role '{role}'")

            # Dead sidebar items check
            for dead_nav in ("_nav_customers", "_nav_analytics", "_nav_settings"):
                if vid.endswith(dead_nav):
                    errors.append(f"{pid}/{vid}: stale unlinked sidebar item must be removed")

            # ActionButton navigation check
            if vtype == "actionButton":
                vlinks = vis.get("visualContainerObjects", {}).get("visualLink", [])
                if not vlinks:
                    errors.append(f"{pid}/{vid}: actionButton missing visualLink")
                else:
                    props = vlinks[0].get("properties", {})
                    ltype = props.get("type", {}).get("expr", {}).get("Literal", {}).get("Value")
                    target = props.get("navigationSection", {}).get("expr", {}).get("Literal", {}).get("Value", "").strip("'")
                    if ltype != "'PageNavigation'" or target not in EXPECTED_PAGES:
                        errors.append(f"{pid}/{vid}: invalid PageNavigation target '{target}'")
                    else:
                        if "_nav_" in vid:
                            sidebar_targets_found.add(target)
                        elif "_btn_" in vid:
                            page_action_targets_found.add(target)
                objs = vis.get("objects", {})
                for obj_key in ("icon", "text", "fill", "outline"):
                    defs = objs.get(obj_key, [])
                    if not isinstance(defs, list) or not defs:
                        errors.append(f"{pid}/{vid}: actionButton missing objects.{obj_key}")
                        continue
                    unselected = [d for d in defs if isinstance(d, dict) and "selector" not in d]
                    default_defs = [
                        d for d in defs if isinstance(d, dict) and d.get("selector", {}).get("id") == "default"
                    ]
                    if not unselected:
                        errors.append(
                            f"{pid}/{vid}: actionButton objects.{obj_key} must have an un-selected card-level 'show' entry"
                        )
                        continue
                    show_val = _literal_val(unselected[0].get("properties", {}).get("show"))
                    if show_val not in {"true", "false"}:
                        errors.append(
                            f"{pid}/{vid}: actionButton objects.{obj_key} un-selected entry must set literal 'show', got {show_val!r}"
                        )
                    if default_defs and "show" in default_defs[0].get("properties", {}):
                        errors.append(
                            f"{pid}/{vid}: actionButton objects.{obj_key} 'show' must not be nested inside selector.id == 'default'"
                        )
                    if obj_key == "text":
                        if show_val != "true":
                            errors.append(f"{pid}/{vid}: actionButton objects.text un-selected 'show' must be 'true'")
                        if not default_defs:
                            errors.append(
                                f"{pid}/{vid}: actionButton objects.text must have a selector.id == 'default' entry"
                            )
                        else:
                            txt_val = _literal_val(default_defs[0].get("properties", {}).get("text"))
                            if (
                                not isinstance(txt_val, str)
                                or len(txt_val) < 3
                                or not (txt_val.startswith("'") and txt_val.endswith("'"))
                                or not txt_val[1:-1].strip()
                            ):
                                errors.append(
                                    f"{pid}/{vid}: actionButton objects.text selector.id == 'default' must have non-empty literal text, got {txt_val!r}"
                                )
                    elif obj_key == "outline":
                        if not default_defs:
                            errors.append(
                                f"{pid}/{vid}: actionButton objects.outline must have a selector.id == 'default' entry"
                            )
                    elif obj_key == "fill" and show_val == "true":
                        if not default_defs or "fillColor" not in default_defs[0].get("properties", {}):
                            errors.append(
                                f"{pid}/{vid}: actionButton objects.fill with show=='true' must have selector.id == 'default' fillColor"
                            )

            # Slicer checks
            if vtype == "slicer":
                projs = qs.get("Values", {}).get("projections", [])
                qref = projs[0].get("queryRef") if projs else ""
                if qref == "india vw_period_options.period_label":
                    period_slicers += 1
                    sel = vis.get("objects", {}).get("selection", [])
                    if not sel or sel[0].get("properties", {}).get("singleSelect", {}).get("expr", {}).get("Literal", {}).get("Value") != "true":
                        errors.append(f"{pid}/{vid}: period slicer must have objects.selection singleSelect: true")
                    if vid.endswith("_hdr_period"):
                        if h < 40:
                            errors.append(f"{pid}/{vid}: period slicer height must be >= 40, got {h}")
                        if vid == "p3_hdr_period" and w < 200:
                            errors.append(f"{pid}/{vid}: p3_hdr_period width must be >= 200, got {w}")
                        hdr = vis.get("objects", {}).get("header", [])
                        hdr_show = _literal_val(hdr[0].get("properties", {}).get("show")) if hdr else None
                        if hdr_show != "false":
                            errors.append(f"{pid}/{vid}: period slicer must set objects.header[0].properties.show == false")
                elif qref == "india dim_date.full_date":
                    date_range_slicers += 1

                if vid in DROPDOWN_SLICERS_BY_PAGE.get(pid, set()):
                    dropdown_slicers_found.add(vid)
                    data_objs = vis.get("objects", {}).get("data", [])
                    mode_val = _literal_val(data_objs[0].get("properties", {}).get("mode")) if data_objs else None
                    if mode_val != "'Dropdown'":
                        errors.append(f"{pid}/{vid}: slicer must use objects.data[0].properties.mode == \"'Dropdown'\", got {mode_val}")

            # Table checks (conditional formatting, sortDefinition, headers, insights & filterConfig)
            if vtype == "tableEx":
                val_projs = qs.get("Values", {}).get("projections", [])
                proj_refs = [p.get("queryRef") for p in val_projs]
                val_rules = vis.get("objects", {}).get("values", [])
                cf_meta = {r.get("selector", {}).get("metadata") for r in val_rules}
                if "india vw_payment_details.risk_score" in cf_meta and "india vw_payment_details.risk_score" not in proj_refs:
                    errors.append(f"{pid}/{vid}: risk_score conditional formatting attached without projecting risk_score")

                if vid in {"p1_b1", "p2_b1", "p4r_b1", "p3_m2"}:
                    expected_dw = [{"dataViewWildcard": {"matchingOption": 1}}]
                    for r in val_rules:
                        sel = r.get("selector", {})
                        if "metadata" in sel and sel.get("data") != expected_dw:
                            errors.append(
                                f"{pid}/{vid}: conditional formatting selector for '{sel.get('metadata')}' "
                                "must include data: [{'dataViewWildcard': {'matchingOption': 1}}]"
                            )

                if vid == "p3_m2":
                    if "_Measures.State Share %" not in cf_meta:
                        errors.append(f"{pid}/{vid}: missing State Share % conditional formatting")
                    expected_p3_m2_headers = {
                        "india vw_payment_details.region_state": "State",
                        "_Measures.Total Transactions": "Txns",
                        "_Measures.State Share %": "Share %",
                        "_Measures.Regional Payment Volume": "Volume",
                    }
                    actual_headers = {p.get("queryRef"): p.get("displayName") for p in val_projs}
                    for qref, exp_dn in expected_p3_m2_headers.items():
                        if actual_headers.get(qref) != exp_dn:
                            errors.append(
                                f"{pid}/{vid}: projection '{qref}' must have displayName '{exp_dn}', got {actual_headers.get(qref)!r}"
                            )

                if re.match(r"^p\d+r?_i\d+$", vid):
                    if len(val_projs) != 1:
                        errors.append(f"{pid}/{vid}: Key Insights row must have exactly 1 projection")
                    else:
                        qref = val_projs[0].get("queryRef", "")
                        meas_name = qref.removeprefix("_Measures.") if qref.startswith("_Measures.") else ""
                        expected_dn = meas_name.removeprefix("Insight ") if meas_name.startswith("Insight ") else ""
                        dn = val_projs[0].get("displayName")
                        if not isinstance(dn, str) or not dn.strip() or dn != expected_dn or dn.startswith("Insight "):
                            errors.append(
                                f"{pid}/{vid}: Key Insights projection '{qref}' must have non-empty displayName '{expected_dn}', got {dn!r}"
                            )
                    ch_list = vis.get("objects", {}).get("columnHeaders", [])
                    ch_wrap = _literal_val(ch_list[0].get("properties", {}).get("wordWrap")) if ch_list else None
                    if ch_wrap != "false":
                        errors.append(
                            f"{pid}/{vid}: Key Insights columnHeaders[0].properties.wordWrap must be 'false', got {ch_wrap!r}"
                        )

                if vid in EXPECTED_SORT_TABLES:
                    exp_entity, exp_prop, exp_dir = EXPECTED_SORT_TABLES[vid]
                    sorts = vis.get("query", {}).get("sortDefinition", {}).get("sort", [])
                    matched_sort = False
                    if isinstance(sorts, list):
                        for s in sorts:
                            col_node = s.get("field", {}).get("Column", {})
                            ent = col_node.get("Expression", {}).get("SourceRef", {}).get("Entity")
                            prop = col_node.get("Property")
                            if ent == exp_entity and prop == exp_prop and s.get("direction") == exp_dir:
                                matched_sort = True
                                break
                    if not matched_sort:
                        errors.append(f"{pid}/{vid}: query.sortDefinition must sort by {exp_entity}.{exp_prop} {exp_dir}")

                if vid in {"p1_b1", "p2_b1", "p4r_b1"}:
                    if "india vw_payment_details.status" not in cf_meta:
                        errors.append(f"{pid}/{vid}: missing status conditional formatting")
                    if vid in {"p2_b1", "p4r_b1"}:
                        if "india vw_payment_details.risk_score" not in proj_refs:
                            errors.append(f"{pid}/{vid}: must project risk_score")
                        if "india vw_payment_details.risk_score" not in cf_meta:
                            errors.append(f"{pid}/{vid}: missing risk_score conditional formatting")
                    fc = vj.get("filterConfig", {})
                    f_props = [f.get("field", {}).get("Measure", {}).get("Property") for f in fc.get("filters", [])]
                    if "Is In Selected Period" not in f_props:
                        errors.append(f"{pid}/{vid}: missing top-level filterConfig for 'Is In Selected Period'")

                if vid == "p5_t1":
                    fc = vj.get("filterConfig", {})
                    flts = fc.get("filters", [])
                    if not flts:
                        errors.append(f"{pid}/{vid}: missing top-level filterConfig for sql_ops_log.channel == 'finpay_india'")
                    else:
                        comp = flts[0].get("filter", {}).get("Where", [{}])[0].get("Condition", {}).get("Comparison", {})
                        right_val = comp.get("Right", {}).get("Literal", {}).get("Value")
                        left_prop = comp.get("Left", {}).get("Column", {}).get("Property")
                        if left_prop != "channel" or right_val != "'finpay_india'":
                            errors.append(f"{pid}/{vid}: filterConfig must filter channel == 'finpay_india'")

        expected_dropdowns = DROPDOWN_SLICERS_BY_PAGE.get(pid, set())
        if expected_dropdowns and dropdown_slicers_found != expected_dropdowns:
            errors.append(
                f"{pid}: missing Dropdown slicer(s) {sorted(expected_dropdowns - dropdown_slicers_found)}"
            )

        # Donut center overlay validation
        valid_center_parent: dict[str, str] = {}
        for vid, (cx1, cy1, cx2, cy2, cz, cvtype, cvis) in visuals_meta.items():
            if not vid.endswith("_center"):
                continue
            parent_id = vid[: -len("_center")]
            parent = visuals_meta.get(parent_id)
            if parent is None or parent[5] != "donutChart":
                errors.append(f"{pid}/{vid}: missing matching parent donutChart '{parent_id}'")
                continue
            px1, py1, px2, py2, pz, _pvtype, _pvis = parent
            ok = True
            if cvtype != "card":
                errors.append(f"{pid}/{vid}: center overlay must be card visual, got {cvtype}")
                ok = False
            if not (px1 < cx1 and py1 < cy1 and cx2 < px2 and cy2 < py2):
                errors.append(f"{pid}/{vid}: center overlay ({cx1},{cy1},{cx2},{cy2}) not strictly inside '{parent_id}' ({px1},{py1},{px2},{py2})")
                ok = False
            if cz <= pz:
                errors.append(f"{pid}/{vid}: center overlay z={cz} must be > parent '{parent_id}' z={pz}")
                ok = False
            vco = cvis.get("visualContainerObjects", {})
            bg_list = vco.get("background", [])
            brd_list = vco.get("border", [])
            bg_show = _literal_val(bg_list[0].get("properties", {}).get("show")) if bg_list else None
            brd_show = _literal_val(brd_list[0].get("properties", {}).get("show")) if brd_list else None
            if bg_show != "false" or brd_show != "false":
                errors.append(
                    f"{pid}/{vid}: center overlay must have transparent background and border (show=false), got bg={bg_show}, border={brd_show}"
                )
                ok = False
            if vid in {"p3_b1_center", "p4r_m2_center"}:
                c_width = cx2 - cx1
                if c_width < 102:
                    errors.append(f"{pid}/{vid}: center overlay width must be >= 102, got {c_width}")
                    ok = False
            if ok:
                valid_center_parent[vid] = parent_id

        # Non-overlapping foreground bounding box check
        for i in range(len(fg_boxes)):
            id1, x1a, y1a, x2a, y2a = fg_boxes[i]
            for j in range(i + 1, len(fg_boxes)):
                id2, x1b, y1b, x2b, y2b = fg_boxes[j]
                if valid_center_parent.get(id1) == id2 or valid_center_parent.get(id2) == id1:
                    continue
                if x1a < x2b and x2a > x1b and y1a < y2b and y2a > y1b:
                    errors.append(f"{pid}: overlapping visuals '{id1}' and '{id2}'")

        if sidebar_targets_found != EXPECTED_SIDEBAR_TARGETS:
            errors.append(f"{pid}: sidebar actionButtons targets {sorted(sidebar_targets_found)} != {sorted(EXPECTED_SIDEBAR_TARGETS)}")
        expected_actions = EXPECTED_PAGE_ACTION_TARGETS.get(pid, set())
        if page_action_targets_found != expected_actions:
            errors.append(f"{pid}: page actionButton targets {sorted(page_action_targets_found)} != {sorted(expected_actions)}")

        if pid == "p5_dbops":
            if period_slicers != 0:
                errors.append(f"{pid}: must omit 7D/30D/90D period slicer")
            if date_range_slicers != 0:
                errors.append(f"{pid}: must not include Date Range slicer")
        else:
            if period_slicers != 1:
                errors.append(f"{pid}: expected exactly 1 period slicer (7D/30D/90D), found {period_slicers}")
            expected_dr = 1 if pid in {"p2_txns", "p4_risk"} else 0
            if date_range_slicers != expected_dr:
                errors.append(f"{pid}: expected {expected_dr} Date Range slicer(s), found {date_range_slicers}")

    return errors


if __name__ == "__main__":
    errs = validate()
    if errs:
        raise SystemExit("VALIDATION FAILED:\n" + "\n".join(errs))
    print("FINPAY PBIP VALIDATION PASSED: 0 errors across DirectQuery model and 5 PT10S APR pages.")
