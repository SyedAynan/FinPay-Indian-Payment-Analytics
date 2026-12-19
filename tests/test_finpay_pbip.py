"""Black-box acceptance tests for FinPay_Dashboard.pbip PBIR/TMDL generation & structural integrity."""

from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

from scripts.validate_finpay_pbip import EXPECTED_PAGES, EXPECTED_TABLES, validate

ROOT_DIR = Path(__file__).resolve().parent.parent
POWERBI_DIR = ROOT_DIR / "powerbi"
REPORT_DIR = POWERBI_DIR / "FinPay_Dashboard.Report"
MODEL_DIR = POWERBI_DIR / "FinPay_Dashboard.SemanticModel"
PYTHON_EXE = sys.executable


def test_finpay_pbip_valid() -> None:
    assert validate() == []


def test_build_and_validate_scripts_exit_zero() -> None:
    build_res = subprocess.run(
        [PYTHON_EXE, str(ROOT_DIR / "scripts" / "build_finpay_pbip.py")],
        cwd=str(ROOT_DIR),
        capture_output=True,
        text=True,
        check=False,
    )
    assert build_res.returncode == 0, build_res.stderr or build_res.stdout
    assert "5 pages" in build_res.stdout

    val_res = subprocess.run(
        [PYTHON_EXE, str(ROOT_DIR / "scripts" / "validate_finpay_pbip.py")],
        cwd=str(ROOT_DIR),
        capture_output=True,
        text=True,
        check=False,
    )
    assert val_res.returncode == 0, val_res.stderr or val_res.stdout
    assert "0 errors" in val_res.stdout


def test_pbip_pages_dimensions_apr_and_theme_resources() -> None:
    pages_dir = REPORT_DIR / "definition" / "pages"
    pages_meta = json.loads((pages_dir / "pages.json").read_text(encoding="utf-8"))
    assert pages_meta.get("pageOrder") == EXPECTED_PAGES

    for pid in EXPECTED_PAGES:
        page_data = json.loads((pages_dir / pid / "page.json").read_text(encoding="utf-8"))
        assert page_data["width"] == 1648
        assert page_data["height"] == 928
        assert page_data["displayOption"] == "FitToPage"
        pr = page_data["objects"]["pageRefresh"][0]["properties"]
        assert pr["show"]["expr"]["Literal"]["Value"] == "true"
        assert pr["duration"]["expr"]["Literal"]["Value"] == "'PT10S'"
        for op in page_data.get("objects", {}).get("outspacePane", []):
            op_props = op.get("properties", {})
            assert "visible" not in op_props, f"{pid}/page.json outspacePane must not set 'visible'"
            assert "expanded" not in op_props, f"{pid}/page.json outspacePane must not set 'expanded'"

    report_data = json.loads((REPORT_DIR / "definition" / "report.json").read_text(encoding="utf-8"))
    outspace = report_data.get("objects", {}).get("outspacePane", [])
    assert len(outspace) == 1, "report.json must define objects.outspacePane"
    outspace_props = outspace[0].get("properties", {})
    assert _literal(outspace_props.get("visible")) == "false"
    assert _literal(outspace_props.get("expanded")) == "false"
    assert report_data.get("settings", {}).get("filterPaneHiddenInEditMode") is True

    reg_dir = REPORT_DIR / "StaticResources" / "RegisteredResources"
    assert sorted(p.name for p in reg_dir.glob("*.json")) == ["FinPayEnterpriseLightTheme.json"]


def test_semantic_model_directquery_and_dax_safety() -> None:
    expr_txt = (MODEL_DIR / "definition" / "expressions.tmdl").read_text(encoding="utf-8")
    assert '"127.0.0.1,1433"' in expr_txt
    assert '"FinTechOpsDB"' in expr_txt

    tables_dir = MODEL_DIR / "definition" / "tables"
    tmdl_files = {p.stem: p for p in tables_dir.glob("*.tmdl")}
    assert EXPECTED_TABLES.issubset(tmdl_files.keys())

    for name, path in tmdl_files.items():
        txt = path.read_text(encoding="utf-8")
        assert "mode: directQuery" in txt, f"{name}.tmdl is not in DirectQuery mode"

    measures_txt = tmdl_files["_Measures"].read_text(encoding="utf-8")
    assert "DATEADD" not in measures_txt.upper()

    for mname in ("Month-over-Month Growth", "Previous Period Failure Rate"):
        line = next(
            (ln for ln in measures_txt.splitlines() if f"measure '{mname}'" in ln),
            "",
        )
        assert line, f"Missing measure '{mname}'"
        for forbidden_wrap in ("[Total Payment Volume]", "[Failure Rate]", "[Failed Transactions]", "[Total Transactions]"):
            assert forbidden_wrap not in line, f"{mname} must not wrap {forbidden_wrap}"
        assert "'india vw_payment_details'[days_ago]" in line


def test_pbir_navigation_conditional_formatting_slicers_and_combos() -> None:
    pages_dir = REPORT_DIR / "definition" / "pages"
    expected_actions = {
        "p1_overview": {"p2_txns", "p3_merch", "p4_risk"},
        "p2_txns": {"p4_risk"},
        "p3_merch": {"p2_txns"},
        "p4_risk": {"p5_dbops"},
        "p5_dbops": set(),
    }
    expected_sidebar_labels = {
        "overview": "Overview",
        "transactions": "Transactions",
        "merchants": "Merchants",
        "risk_monitor": "Risk Monitor",
        "database_ops": "Database Ops",
    }
    expected_action_labels = {
        "p1_btn_merch": "State Details →",
        "p1_btn_txns": "View All →",
        "p1_btn_risk": "Risk Monitor →",
        "p2_btn_risk": "Risk Analysis →",
        "p3_btn_txns": "View Details →",
        "p4r_btn_dbops": "View All →",
    }
    expected_cf_targets = {
        "p1_b1": {"india vw_payment_details.status"},
        "p2_b1": {"india vw_payment_details.status", "india vw_payment_details.risk_score"},
        "p4r_b1": {"india vw_payment_details.status", "india vw_payment_details.risk_score"},
        "p3_m2": {"_Measures.State Share %"},
    }
    seen_charts: set[str] = set()
    seen_action_buttons: set[str] = set()

    for pid in EXPECTED_PAGES:
        sidebar_targets: set[str] = set()
        sidebar_labels_seen: set[str] = set()
        page_action_targets: set[str] = set()
        period_slicers = 0
        visuals_by_id: dict[str, dict] = {}

        for vf in (pages_dir / pid / "visuals").glob("*/visual.json"):
            vj = json.loads(vf.read_text(encoding="utf-8"))
            vid = vj["name"]
            visuals_by_id[vid] = vj
            vis = vj["visual"]
            vtype = vis.get("visualType")

            # Never nest filterConfig inside visual
            assert "filterConfig" not in vis

            # No dead unlinked sidebar items
            assert not vid.endswith(("_nav_customers", "_nav_analytics", "_nav_settings"))

            if vtype == "actionButton":
                vlinks = vis.get("visualContainerObjects", {}).get("visualLink", [])
                assert len(vlinks) == 1
                props = vlinks[0]["properties"]
                assert props["type"]["expr"]["Literal"]["Value"] == "'PageNavigation'"
                target = props["navigationSection"]["expr"]["Literal"]["Value"].strip("'")
                assert target in EXPECTED_PAGES

                objs = vis.get("objects", {})
                text_defs = objs.get("text", [])
                assert len(text_defs) >= 2, f"{pid}/{vid}: actionButton objects.text must have show + default entries"
                text_show_entry = next((d for d in text_defs if "selector" not in d), None)
                assert text_show_entry is not None, f"{pid}/{vid}: objects.text missing card-level show entry without selector"
                assert _literal(text_show_entry["properties"].get("show")) == "true"

                text_def_entry = next((d for d in text_defs if d.get("selector", {}).get("id") == "default"), None)
                assert text_def_entry is not None, f"{pid}/{vid}: objects.text missing selector.id == 'default' entry"
                label_lit = _literal(text_def_entry["properties"].get("text"))
                assert isinstance(label_lit, str) and len(label_lit.strip("'")) > 0, (
                    f"{pid}/{vid}: actionButton text literal must be non-empty, got {label_lit}"
                )
                label_val = label_lit.strip("'")

                fill_defs = objs.get("fill", [])
                fill_show_entry = next((d for d in fill_defs if "selector" not in d), None)
                assert fill_show_entry is not None, f"{pid}/{vid}: objects.fill missing card-level show entry"
                fill_show_val = _literal(fill_show_entry["properties"].get("show"))
                assert fill_show_val in {"true", "false"}
                if fill_show_val == "true":
                    fill_def_entry = next((d for d in fill_defs if d.get("selector", {}).get("id") == "default"), None)
                    assert fill_def_entry is not None, f"{pid}/{vid}: objects.fill missing selector.id == 'default' entry"
                    assert "fillColor" in fill_def_entry["properties"]

                outline_defs = objs.get("outline", [])
                assert len(outline_defs) >= 2, f"{pid}/{vid}: objects.outline must have card-level show + default entries"
                outline_show_entry = next((d for d in outline_defs if "selector" not in d), None)
                assert outline_show_entry is not None, f"{pid}/{vid}: objects.outline missing card-level show entry"
                assert _literal(outline_show_entry["properties"].get("show")) in {"true", "false"}
                outline_def_entry = next((d for d in outline_defs if d.get("selector", {}).get("id") == "default"), None)
                assert outline_def_entry is not None, f"{pid}/{vid}: objects.outline missing selector.id == 'default' entry"

                if "_nav_" in vid:
                    sidebar_targets.add(target)
                    slug = vid.split("_nav_", 1)[1]
                    assert label_val == expected_sidebar_labels[slug], (
                        f"{pid}/{vid}: expected sidebar label '{expected_sidebar_labels[slug]}', got '{label_val}'"
                    )
                    sidebar_labels_seen.add(label_val)
                elif "_btn_" in vid:
                    page_action_targets.add(target)
                    seen_action_buttons.add(vid)
                    assert fill_show_val == "true", f"{pid}/{vid}: page action button must enable fill.show == true"
                    assert label_val == expected_action_labels[vid], (
                        f"{pid}/{vid}: expected action label '{expected_action_labels[vid]}', got '{label_val}'"
                    )

            if vtype == "slicer":
                projs = vis.get("query", {}).get("queryState", {}).get("Values", {}).get("projections", [])
                if projs and projs[0].get("queryRef") == "india vw_period_options.period_label":
                    period_slicers += 1

            if vtype == "lineClusteredColumnComboChart":
                seen_charts.add(vid)
                qs = vis.get("query", {}).get("queryState", {})
                assert "ColumnY" not in qs, f"{pid}/{vid}: legacy 'ColumnY' bucket must not be used"
                assert "LineY" not in qs, f"{pid}/{vid}: legacy 'LineY' bucket must not be used"
                assert {"Category", "Y", "Y2"}.issubset(qs.keys())
                for role in ("Category", "Y", "Y2"):
                    assert qs[role].get("projections"), f"{pid}/{vid}: combo role '{role}' has empty projections"

            if vtype in {"lineChart", "clusteredBarChart", "clusteredColumnChart", "donutChart", "filledMap"}:
                seen_charts.add(vid)
                qs = vis.get("query", {}).get("queryState", {})
                for role in ("Category", "Y"):
                    assert qs.get(role, {}).get("projections"), (
                        f"{pid}/{vid} ({vtype}): queryState role '{role}' must have non-empty projections"
                    )

            if vtype == "tableEx":
                val_rules = vis.get("objects", {}).get("values", [])
                proj_refs = [
                    p.get("queryRef")
                    for p in vis.get("query", {}).get("queryState", {}).get("Values", {}).get("projections", [])
                ]
                cf_meta = {r.get("selector", {}).get("metadata") for r in val_rules}
                if "india vw_payment_details.risk_score" in cf_meta:
                    assert "india vw_payment_details.risk_score" in proj_refs

                if vid in expected_cf_targets:
                    by_meta = {
                        r.get("selector", {}).get("metadata"): r
                        for r in val_rules
                        if r.get("selector", {}).get("metadata")
                    }
                    for target_meta in expected_cf_targets[vid]:
                        assert target_meta in by_meta, f"{pid}/{vid}: missing CF rule for '{target_meta}'"
                        sel = by_meta[target_meta].get("selector", {})
                        assert sel.get("data") == [{"dataViewWildcard": {"matchingOption": 1}}], (
                            f"{pid}/{vid}: CF rule '{target_meta}' must set selector.data dataViewWildcard matchingOption=1"
                        )

        assert sidebar_targets == set(EXPECTED_PAGES)
        assert sidebar_labels_seen == set(expected_sidebar_labels.values())
        assert page_action_targets == expected_actions[pid]
        if pid == "p5_dbops":
            assert period_slicers == 0
        else:
            assert period_slicers == 1

    assert seen_action_buttons == set(expected_action_labels.keys())
    expected_charts = {
        "p1_m1",
        "p2_m1",
        "p3_m3",
        "p3_b2",
        "p4r_m3",
        "p4r_m1",
        "p1_m4",
        "p1_m2",
        "p2_m2",
        "p2_m3",
        "p3_b1",
        "p4r_m2",
        "p1_m3",
        "p3_m1",
    }
    assert expected_charts.issubset(seen_charts)

    # Verify top-level filterConfig on p1_b1, p2_b1, p4r_b1, and p5_t1
    for pid, vid in (("p1_overview", "p1_b1"), ("p2_txns", "p2_b1"), ("p4_risk", "p4r_b1"), ("p5_dbops", "p5_t1")):
        vj = json.loads((pages_dir / pid / "visuals" / vid / "visual.json").read_text(encoding="utf-8"))
        fc = vj.get("filterConfig", {})
        flts = fc.get("filters", [])
        assert len(flts) >= 1
        fdef = flts[0]["filter"]
        assert fdef["Version"] == 2
        assert fdef.get("From")
        assert fdef.get("Where")
        if vid == "p5_t1":
            comp = fdef["Where"][0]["Condition"]["Comparison"]
            assert comp["Left"]["Column"]["Property"] == "channel"
            assert comp["Right"]["Literal"]["Value"] == "'finpay_india'"


def _load_page_visuals(pid: str) -> dict[str, dict]:
    pages_dir = REPORT_DIR / "definition" / "pages"
    visuals: dict[str, dict] = {}
    for vf in (pages_dir / pid / "visuals").glob("*/visual.json"):
        vj = json.loads(vf.read_text(encoding="utf-8"))
        visuals[vj["name"]] = vj
    return visuals


def _literal(node: object) -> str | None:
    if isinstance(node, dict):
        return node.get("expr", {}).get("Literal", {}).get("Value")
    return None


def test_svg_assets_manifest_and_image_bindings() -> None:
    reg_dir = REPORT_DIR / "StaticResources" / "RegisteredResources"
    svg_on_disk = {p.name for p in reg_dir.glob("*.svg")}
    expected_core_svgs = {
        "finpay_logo.svg",
        "digital_india_badge.svg",
        "header_skyline_bg.svg",
        "upi_phone_graphic.svg",
        "icon_status_connected.svg",
        "icon_calendar.svg",
    }
    assert expected_core_svgs.issubset(svg_on_disk)

    report_data = json.loads((REPORT_DIR / "definition" / "report.json").read_text(encoding="utf-8"))
    reg_pkg = next(
        pkg
        for pkg in report_data["resourcePackages"]
        if pkg.get("name") == "RegisteredResources" or pkg.get("type") == "RegisteredResources"
    )
    items = reg_pkg["items"]
    assert any(
        it.get("type") == "CustomTheme" and it.get("name") == "FinPayEnterpriseLightTheme.json"
        for it in items
    )
    registered_images = {it["name"]: it for it in items if it.get("type") == "Image"}
    assert set(registered_images.keys()) == svg_on_disk
    for name, item in registered_images.items():
        assert item.get("path") == name
        assert (reg_dir / name).exists()

    shell_prefixes = {
        "p1_overview": "p1",
        "p2_txns": "p2",
        "p3_merch": "p3",
        "p4_risk": "p4",
        "p5_dbops": "p5",
    }
    kpi_badge_ids = {
        "p1_overview": [f"p1_k{i}_ico" for i in range(1, 5)],
        "p2_txns": [f"p2_k{i}_ico" for i in range(1, 5)],
        "p3_merch": [f"p3_k{i}_ico" for i in range(1, 5)],
        "p4_risk": [f"p4r_k{i}_ico" for i in range(1, 5)],
        "p5_dbops": [f"p5_c{i}_ico" for i in range(1, 6)],
    }

    for pid in EXPECTED_PAGES:
        visuals = _load_page_visuals(pid)
        prefix = shell_prefixes[pid]
        expected_shell_imgs = {
            f"{prefix}_sb_logo": "finpay_logo.svg",
            f"{prefix}_sb_di": "digital_india_badge.svg",
            f"{prefix}_hdr_bg": "header_skyline_bg.svg",
        }
        if pid == "p1_overview":
            expected_shell_imgs["p1_upi_img"] = "upi_phone_graphic.svg"
        elif pid == "p2_txns":
            expected_shell_imgs["p2_upi_img"] = "upi_phone_graphic.svg"

        for img_id, expected_file in expected_shell_imgs.items():
            assert img_id in visuals, f"{pid} missing image visual '{img_id}'"
            vis = visuals[img_id]["visual"]
            assert vis["visualType"] == "image"
            rpi = vis["objects"]["general"][0]["properties"]["imageUrl"]["expr"]["ResourcePackageItem"]
            assert rpi == {
                "PackageName": "RegisteredResources",
                "PackageType": 1,
                "ItemName": expected_file,
            }

        for badge_id in kpi_badge_ids[pid]:
            assert badge_id in visuals, f"{pid} missing KPI badge visual '{badge_id}'"
            assert visuals[badge_id]["visual"]["visualType"] == "image"

        for vid, vj in visuals.items():
            vis = vj["visual"]
            if vis.get("visualType") == "image":
                rpi = vis["objects"]["general"][0]["properties"]["imageUrl"]["expr"]["ResourcePackageItem"]
                assert rpi["PackageName"] == "RegisteredResources"
                assert rpi["PackageType"] == 1
                assert rpi["ItemName"] in svg_on_disk


def test_donut_center_overlays_and_kpi_sparklines() -> None:
    expected_centers = [
        ("p1_overview", "p1_m2_center", "p1_m2", "Center Label Total Volume"),
        ("p2_txns", "p2_m2_center", "p2_m2", "Center Label Txn Count"),
        ("p2_txns", "p2_m3_center", "p2_m3", "Center Label Volume"),
        ("p3_merch", "p3_b1_center", "p3_b1", "Center Label Success Rate"),
        ("p4_risk", "p4r_m2_center", "p4r_m2", "Center Label Failure Rate"),
    ]
    pages_cache = {pid: _load_page_visuals(pid) for pid in EXPECTED_PAGES}

    for pid, cid, parent_id, expected_measure in expected_centers:
        visuals = pages_cache[pid]
        assert cid in visuals, f"{pid} missing donut center overlay '{cid}'"
        assert parent_id in visuals, f"{pid} missing parent donut '{parent_id}'"

        c_vj = visuals[cid]
        p_vj = visuals[parent_id]
        assert p_vj["visual"]["visualType"] == "donutChart"
        assert c_vj["visual"]["visualType"] == "card"

        c_pos = c_vj["position"]
        p_pos = p_vj["position"]
        assert p_pos["x"] < c_pos["x"]
        assert p_pos["y"] < c_pos["y"]
        assert c_pos["x"] + c_pos["width"] < p_pos["x"] + p_pos["width"]
        assert c_pos["y"] + c_pos["height"] < p_pos["y"] + p_pos["height"]
        assert c_pos["z"] > p_pos["z"]

        vco = c_vj["visual"]["visualContainerObjects"]
        assert _literal(vco["background"][0]["properties"]["show"]) == "false"
        assert _literal(vco["border"][0]["properties"]["show"]) == "false"

        projs = c_vj["visual"]["query"]["queryState"]["Values"]["projections"]
        assert projs[0]["queryRef"] == f"_Measures.{expected_measure}"

        if cid in {"p3_b1_center", "p4r_m2_center"}:
            assert c_pos["width"] >= 102, f"{pid}/{cid} width must be >= 102 to avoid label clipping, got {c_pos['width']}"
            lbl_props = c_vj["visual"]["objects"]["labels"][0]["properties"]
            assert _literal(lbl_props.get("fontSize")) == "10.5D"

    expected_deltas = {
        "p1_overview": [f"p1_k{i}_delta" for i in range(1, 5)],
        "p2_txns": [f"p2_k{i}_delta" for i in range(1, 5)],
        "p3_merch": [f"p3_k{i}_delta" for i in range(1, 5)],
        "p4_risk": [f"p4r_k{i}_delta" for i in range(1, 5)],
    }
    for pid, visuals in pages_cache.items():
        spark_visuals = [vid for vid in visuals if vid.endswith("_spark")]
        assert not spark_visuals, f"{pid}: broken *_spark micro-charts must be removed, found {spark_visuals}"

        title_visuals = [vid for vid, vj in visuals.items() if vid.endswith("_title") and vj["visual"].get("visualType") == "textbox"]
        assert title_visuals, f"{pid}: missing section header *_title visuals"
        for tid in title_visuals:
            if tid.endswith("_hdr_title"):
                continue
            th = visuals[tid]["position"]["height"]
            assert th >= 38, f"{pid}/{tid} height must be >= 38 to prevent textbox vertical scrollbar, got {th}"

    for pid, delta_ids in expected_deltas.items():
        visuals = pages_cache[pid]
        for did in delta_ids:
            assert did in visuals, f"{pid} missing KPI delta card '{did}'"
            dw = visuals[did]["position"]["width"]
            assert dw >= 200, f"{pid}/{did} width must be >= 200, got {dw}"


def test_key_insights_wrapping_tables_slicers_and_sort() -> None:
    pages_cache = {pid: _load_page_visuals(pid) for pid in EXPECTED_PAGES}
    insight_groups = {
        "p1_overview": [f"p1_i{i}" for i in range(1, 5)],
        "p2_txns": [f"p2_i{i}" for i in range(1, 5)],
        "p3_merch": [f"p3_i{i}" for i in range(1, 5)],
        "p4_risk": [f"p4r_i{i}" for i in range(1, 5)],
    }

    for pid, insight_ids in insight_groups.items():
        visuals = pages_cache[pid]
        for iid in insight_ids:
            assert iid in visuals, f"{pid} missing insight row '{iid}'"
            vis = visuals[iid]["visual"]
            assert vis["visualType"] == "tableEx"
            projs = vis["query"]["queryState"]["Values"]["projections"]
            assert len(projs) == 1
            qref = projs[0]["queryRef"]
            assert qref.startswith("_Measures.Insight ")
            expected_display = qref.removeprefix("_Measures.Insight ")
            assert projs[0].get("displayName") == expected_display, (
                f"{pid}/{iid}: displayName must strip 'Insight ' prefix -> '{expected_display}', got {projs[0].get('displayName')}"
            )

            objs = vis["objects"]
            ch_props = objs["columnHeaders"][0]["properties"]
            assert _literal(ch_props.get("show")) == "false"
            assert _literal(ch_props.get("wordWrap")) == "false"
            val_props = objs["values"][0]["properties"]
            assert _literal(val_props.get("wordWrap")) == "true"
            assert _literal(val_props.get("fontSize")) == "8.5D"

            bg_vj = visuals.get(f"{iid}_bg")
            assert bg_vj is not None, f"{pid} missing insight backdrop '{iid}_bg'"
            if pid in {"p1_overview", "p2_txns"}:
                prefix = "p1" if pid == "p1_overview" else "p2"
                upi_pos = visuals[f"{prefix}_upi_img"]["position"]
                assert bg_vj["position"]["width"] >= 388, f"{pid}/{iid}_bg width must be >= 388"
                assert bg_vj["position"]["height"] >= 62, f"{pid}/{iid}_bg height must be >= 62"
                assert bg_vj["position"]["x"] + bg_vj["position"]["width"] < upi_pos["x"], (
                    f"{pid}/{iid}_bg right edge must be < {prefix}_upi_img.x"
                )
            elif pid == "p3_merch":
                assert bg_vj["position"]["height"] >= 64, f"{pid}/{iid}_bg height must be >= 64"

    # Layout coordinate & clearance invariants (including *_bg backdrops exempted from fg overlap checks)
    for pid, prefix in (("p1_overview", "p1"), ("p2_txns", "p2")):
        vis_map = pages_cache[pid]
        upi_pos = vis_map[f"{prefix}_upi_img"]["position"]
        ins_bg = vis_map[f"{prefix}_ins_bg"]["position"]
        assert upi_pos["x"] >= ins_bg["x"]
        assert upi_pos["y"] >= ins_bg["y"]
        assert upi_pos["x"] + upi_pos["width"] <= ins_bg["x"] + ins_bg["width"]
        assert upi_pos["y"] + upi_pos["height"] <= ins_bg["y"] + ins_bg["height"]
        i4_bg = vis_map[f"{prefix}_i4_bg"]["position"]
        assert i4_bg["y"] + i4_bg["height"] <= 860, f"{pid}/{prefix}_i4_bg bottom must be <= 860"

    p3_vis = pages_cache["p3_merch"]
    p3_m1_pos = p3_vis["p3_m1"]["position"]
    p3_m2_pos = p3_vis["p3_m2"]["position"]
    p3_map_bg_pos = p3_vis["p3_map_bg"]["position"]
    assert p3_m1_pos["x"] + p3_m1_pos["width"] < p3_m2_pos["x"], "p3_m1 right edge must be < p3_m2.x"
    assert p3_m2_pos["x"] + p3_m2_pos["width"] <= p3_map_bg_pos["x"] + p3_map_bg_pos["width"], (
        "p3_m2 right edge must stay within p3_map_bg"
    )

    p3_ref_bg_pos = p3_vis["p3_hdr_ref_bg"]["position"]
    p3_period_pos = p3_vis["p3_hdr_period"]["position"]
    assert p3_ref_bg_pos["x"] + p3_ref_bg_pos["width"] < p3_period_pos["x"], (
        "p3_hdr_ref_bg right edge must be < p3_hdr_period.x"
    )
    assert p3_period_pos["x"] + p3_period_pos["width"] <= 1648, "p3_hdr_period must fit within 1648px canvas"

    for pid, title_pairs in (
        ("p2_txns", (("p2_m2", "p2_m2_title"), ("p2_m3", "p2_m3_title"))),
        ("p4_risk", (("p4r_m2", "p4r_m2_title"), ("p4r_m3", "p4r_m3_title"))),
    ):
        vis_map = pages_cache[pid]
        for chart_id, title_id in title_pairs:
            chart_pos = vis_map[chart_id]["position"]
            title_pos = vis_map[title_id]["position"]
            assert chart_pos["y"] >= title_pos["y"] + title_pos["height"], (
                f"{pid}/{chart_id}.y ({chart_pos['y']}) must clear {title_id} bottom ({title_pos['y'] + title_pos['height']})"
            )

    for pid, slicer_id in (
        ("p1_overview", "p1_hdr_period"),
        ("p2_txns", "p2_hdr_period"),
        ("p3_merch", "p3_hdr_period"),
        ("p4_risk", "p4_hdr_period"),
    ):
        vj = pages_cache[pid][slicer_id]
        assert vj["position"]["height"] >= 40
        if slicer_id == "p3_hdr_period":
            assert vj["position"]["width"] >= 200, f"p3_hdr_period width must be >= 200, got {vj['position']['width']}"
        objs = vj["visual"]["objects"]
        assert _literal(objs["header"][0]["properties"]["show"]) == "false"
        assert _literal(objs["selection"][0]["properties"]["singleSelect"]) == "true"

    p3_m2 = pages_cache["p3_merch"]["p3_m2"]
    p3_m2_projs = p3_m2["visual"]["query"]["queryState"]["Values"]["projections"]
    expected_p3_m2_headers = {
        "india vw_payment_details.region_state": "State",
        "_Measures.Total Transactions": "Txns",
        "_Measures.State Share %": "Share %",
        "_Measures.Regional Payment Volume": "Volume",
    }
    assert {p["queryRef"]: p.get("displayName") for p in p3_m2_projs} == expected_p3_m2_headers

    for pid, slicer_ids in (
        ("p2_txns", [f"p2_s{i}" for i in range(1, 7)]),
        ("p4_risk", [f"p4r_s{i}" for i in range(1, 7)]),
    ):
        for sid in slicer_ids:
            vj = pages_cache[pid][sid]
            assert vj["visual"]["visualType"] == "slicer"
            assert _literal(vj["visual"]["objects"]["data"][0]["properties"]["mode"]) == "'Dropdown'"

    for pid, tid, col_prop in (
        ("p1_overview", "p1_b1", "created_at"),
        ("p2_txns", "p2_b1", "created_at"),
        ("p4_risk", "p4r_b1", "created_at"),
        ("p5_dbops", "p5_t1", "op_id"),
    ):
        sorts = pages_cache[pid][tid]["visual"]["query"]["sortDefinition"]["sort"]
        assert any(
            s.get("field", {}).get("Column", {}).get("Property") == col_prop and s.get("direction") == "Descending"
            for s in sorts
        )


def test_page5_restyled_shell_and_extended_dax_schema() -> None:
    p5_visuals = _load_page_visuals("p5_dbops")
    expected_p5_shell = {
        "p5_sb_logo",
        "p5_sb_di",
        "p5_hdr_bg",
        "p5_t1_bg",
        "p5_ftr_bg",
        *(f"p5_c{i}_bg" for i in range(1, 6)),
    }
    assert expected_p5_shell.issubset(p5_visuals.keys())
    for vid in expected_p5_shell:
        if vid.endswith("_bg"):
            assert p5_visuals[vid]["position"]["z"] < 1000

    assert not any(vj["visual"].get("visualType") == "slicer" for vj in p5_visuals.values())

    vd_tmdl = (MODEL_DIR / "definition" / "tables" / "india vw_payment_details.tmdl").read_text(encoding="utf-8")
    assert "\tcolumn region_state_india" in vd_tmdl
    rsi_block = vd_tmdl.split("\tcolumn region_state_india", 1)[1].split("\tcolumn ", 1)[0].split("\tpartition ", 1)[0]
    assert "dataCategory: StateOrProvince" in rsi_block

    measures_txt = (MODEL_DIR / "definition" / "tables" / "_Measures.tmdl").read_text(encoding="utf-8")
    sel_line = next(ln for ln in measures_txt.splitlines() if "measure 'Selected Period Days'" in ln)
    assert "30" in sel_line

    for mname in (
        "Selected Period Label",
        "Total Payment Volume Display",
        "Total Transactions Display",
        "Transactions Growth",
        "Approval Rate Delta",
        "Risky Transaction Rate",
        "Risky Rate Delta",
        "Blocked Growth",
        "Delta Color Pending",
        "Delta Color Risky",
        "Delta Color Blocked",
        "Top Merchant Display",
        "Top Region Display",
        "State Share Bg Color",
        "Center Label Total Volume",
        "Center Label Txn Count",
        "Center Label Volume",
        "Center Label Success Rate",
        "Center Label Failure Rate",
    ):
        assert f"\tmeasure '{mname}' =" in measures_txt
