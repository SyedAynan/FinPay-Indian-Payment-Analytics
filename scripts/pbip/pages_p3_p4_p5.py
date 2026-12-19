"""PBIR page builders for Page 3 (Merchant & Regional), Page 4 (Risk & Failure), and Page 5 (Database Ops)."""

from __future__ import annotations

from .components import (
    _action_button,
    _channel_filter_config,
    _combo_chart,
    _donut_with_center,
    _filled_map,
    _filter_pill,
    _footer,
    _header,
    _insight_row,
    _kpi_tile,
    _line_chart,
    _period_filter_config,
    _section_card,
    _sidebar,
    _slicer,
    _table,
)

P_ENT = "india vw_payment_details"


def build_page_3() -> tuple[str, str, list[dict]]:
    """Build Page 3 (`p3_merch` — `Merchant & Regional Analytics`)."""
    visuals: list[dict] = []
    visuals.extend(_sidebar("p3", "Merchants"))
    visuals.extend(
        _header(
            "p3",
            "FinPay – Merchant & Regional Analytics",
            "Explore merchant performance and regional insights across India.",
            period_mode="slicer",
        )
    )

    # Row 1: 4 KPI Cards (y=90, h=110)
    visuals.extend(
        _kpi_tile(
            "p3_k1",
            228,
            90,
            340,
            110,
            "Top Merchant by Volume",
            "Top Merchant Display",
            "kpi_merchant.svg",
            val_color="#102C5B",
            val_size=13,
            delta_meas="Top Merchant Delta Label",
            delta_color="#16B978",
            spark_cat_e=P_ENT,
            spark_cat_c="merchant_name",
            spark_meas="Merchant Payment Volume",
            spark_color="#2878F0",
            spark_vtype="clusteredColumnChart",
        )
    )
    visuals.extend(
        _kpi_tile(
            "p3_k2",
            582,
            90,
            341,
            110,
            "Top Region",
            "Top Region Display",
            "kpi_region.svg",
            val_color="#102C5B",
            val_size=13,
            delta_meas="Top Region Delta Label",
            delta_color="#16B978",
            spark_cat_e=P_ENT,
            spark_cat_c="region_state",
            spark_meas="Regional Payment Volume",
            spark_color="#2878F0",
            spark_vtype="clusteredColumnChart",
        )
    )
    visuals.extend(
        _kpi_tile(
            "p3_k3",
            937,
            90,
            341,
            110,
            "Total Merchants",
            "Total Merchants",
            "kpi_handshake.svg",
            val_color="#102C5B",
            val_size=20,
            delta_meas="Transactions Delta Label",
            delta_color_meas="Delta Color Txns",
            spark_cat_e=P_ENT,
            spark_cat_c="payment_date",
            spark_meas="Total Merchants",
            spark_color="#2878F0",
            spark_vtype="clusteredColumnChart",
        )
    )
    visuals.extend(
        _kpi_tile(
            "p3_k4",
            1292,
            90,
            340,
            110,
            "Merchant Share (Top 5)",
            "Top 5 Merchant Share",
            "kpi_cart.svg",
            val_color="#102C5B",
            val_size=20,
            delta_meas="Volume Delta Label",
            delta_color_meas="Delta Color Volume",
            spark_cat_e=P_ENT,
            spark_cat_c="merchant_name",
            spark_meas="Merchant Payment Volume",
            spark_color="#2878F0",
            spark_vtype="clusteredColumnChart",
        )
    )

    # Row 2: 2 Wide Analytical Panels (y=212, h=326)
    # Left (x=228, w=686): India – Statewise Payment Performance
    visuals.extend(
        _section_card(
            "p3_map",
            228,
            212,
            686,
            326,
            "India – Statewise Payment Performance",
            "sec_map_pin.svg",
            title_w=380,
        )
    )
    visuals.append(
        _filled_map(
            "p3_m1",
            236,
            254,
            296,
            278,
            P_ENT,
            "region_state_india",
            "Regional Payment Volume",
            z=2000,
            transparent=True,
            show_title=False,
        )
    )
    visuals.append(
        _table(
            "p3_m2",
            538,
            254,
            368,
            278,
            "Statewise Breakdown",
            [
                ("col", P_ENT, "region_state"),
                ("meas", "_Measures", "Total Transactions"),
                ("meas", "_Measures", "State Share %"),
                ("meas", "_Measures", "Regional Payment Volume"),
            ],
            sort_col=("meas", "_Measures", "Total Transactions"),
            sort_dir="Descending",
            z=3000,
            transparent=True,
            show_title=False,
            state_share_cf=True,
            display_names={
                "india vw_payment_details.region_state": "State",
                "_Measures.Total Transactions": "Txns",
                "_Measures.State Share %": "Share %",
                "_Measures.Regional Payment Volume": "Volume",
            },
        )
    )

    # Right (x=928, w=704): Merchant Performance
    visuals.extend(_section_card("p3_m3", 928, 212, 704, 326, "Merchant Performance", "sec_trend.svg", title_w=300))
    visuals.append(
        _combo_chart(
            "p3_m3",
            936,
            254,
            688,
            278,
            P_ENT,
            "merchant_name",
            "Merchant Payment Volume",
            "Total Transactions",
            z=2000,
            transparent=True,
            show_title=False,
            show_labels=True,
        )
    )

    # Row 3: 3 Bottom Panels (y=548, h=312)
    # Left (x=228, w=412): Gateway Performance
    visuals.extend(_section_card("p3_b1", 228, 548, 412, 312, "Gateway Performance", "sec_trophy.svg", title_w=300))
    visuals.extend(
        _donut_with_center(
            "p3_b1",
            236,
            590,
            396,
            264,
            P_ENT,
            "gateway_name",
            "Total Payment Volume",
            "Center Label Success Rate",
            301,
            694,
            106,
            56,
            z=2000,
            center_z=2500,
            center_val_size=10.5,
        )
    )

    # Center (x=654, w=434): Regional Performance
    visuals.extend(_section_card("p3_b2", 654, 548, 434, 312, "Regional Performance", "sec_trend.svg", title_w=300))
    visuals.append(
        _combo_chart(
            "p3_b2",
            662,
            590,
            418,
            264,
            P_ENT,
            "zone_name",
            "Regional Payment Volume",
            "Total Transactions",
            z=2000,
            transparent=True,
            show_title=False,
            show_labels=True,
        )
    )

    # Right (x=1102, w=530): Key Insights
    visuals.extend(_section_card("p3_ins", 1102, 548, 530, 312, "Key Insights", "sec_lightbulb.svg", title_w=200))
    visuals.append(
        _action_button(
            "p3_btn_txns",
            1492,
            554,
            3500,
            126,
            28,
            "View Details →",
            target_page="p2_txns",
            bg="#EAF2FE",
            fg="#2878F0",
            size=9,
            bold=True,
            border=False,
            h_align="center",
            radius=6,
            transparent=False,
            hide_header=True,
        )
    )
    for vid, y_pos, icon_svg, meas in (
        ("p3_i1", 588, "ins_trend_green.svg", "Insight Top Merchant"),
        ("p3_i2", 655, "ins_upi_blue.svg", "Insight Top Region"),
        ("p3_i3", 722, "ins_warn_amber.svg", "Insight Top Gateway"),
        ("p3_i4", 789, "ins_trophy_purple.svg", "Insight Failure Health"),
    ):
        visuals.extend(_insight_row(vid, 1116, y_pos, 502, 64, icon_svg, meas, icon_size=34, z=1000))

    visuals.extend(_footer("p3"))
    return ("p3_merch", "Merchant & Regional Analytics", visuals)


def build_page_4() -> tuple[str, str, list[dict]]:
    """Build Page 4 (`p4_risk` — `Payment Risk & Failure Analysis`)."""
    visuals: list[dict] = []
    visuals.extend(_sidebar("p4", "Risk Monitor"))
    visuals.extend(
        _header(
            "p4",
            "FinPay – Payment Risk & Failure Analysis",
            "Monitor failures, detect risks and ensure secure transactions.",
            period_mode="label",
        )
    )

    # Top Filter Strip (y=86, h=58)
    for vid, x_pos, title, entity, col, icon_svg in (
        ("p4r_s1", 228, "Date Range", "india dim_date", "full_date", "icon_calendar.svg"),
        ("p4r_s2", 464, "Payment Method", P_ENT, "payment_method", "flt_method.svg"),
        ("p4r_s3", 700, "Merchant", P_ENT, "merchant_name", "flt_merchant.svg"),
        ("p4r_s4", 936, "Gateway", P_ENT, "gateway_name", "flt_gateway.svg"),
        ("p4r_s5", 1172, "Region", P_ENT, "region_state", "sec_map_pin.svg"),
        ("p4r_s6", 1408, "Status", P_ENT, "status", "flt_check.svg"),
    ):
        visuals.extend(_filter_pill(vid, x_pos, 86, 224, 58, title, entity, col, icon_svg))

    # Row 1: 4 KPI Cards (y=154, h=104)
    visuals.extend(
        _kpi_tile(
            "p4r_k1",
            228,
            154,
            340,
            104,
            "Failed Transactions",
            "Failure Rate",
            "kpi_failed_tri.svg",
            val_color="#102C5B",
            val_size=20,
            delta_meas="Failure Delta Label",
            delta_color_meas="Delta Color Failure",
            spark_cat_e=P_ENT,
            spark_cat_c="payment_date",
            spark_meas="Failure Rate",
            spark_color="#EA4561",
            spark_vtype="areaChart",
        )
    )
    visuals.extend(
        _kpi_tile(
            "p4r_k2",
            582,
            154,
            341,
            104,
            "Pending Transactions",
            "Pending Rate",
            "kpi_pending_clock.svg",
            val_color="#102C5B",
            val_size=20,
            delta_meas="Pending Delta Label",
            delta_color_meas="Delta Color Pending",
            spark_cat_e=P_ENT,
            spark_cat_c="payment_date",
            spark_meas="Pending Rate",
            spark_color="#F5A623",
            spark_vtype="areaChart",
        )
    )
    visuals.extend(
        _kpi_tile(
            "p4r_k3",
            937,
            154,
            341,
            104,
            "Risky Transactions",
            "Risky Transaction Rate",
            "kpi_risk_shield.svg",
            val_color="#102C5B",
            val_size=20,
            delta_meas="Risky Rate Delta Label",
            delta_color_meas="Delta Color Risky",
            spark_cat_e=P_ENT,
            spark_cat_c="payment_date",
            spark_meas="Risky Transaction Rate",
            spark_color="#16B978",
            spark_vtype="areaChart",
        )
    )
    visuals.extend(
        _kpi_tile(
            "p4r_k4",
            1292,
            154,
            340,
            104,
            "Fraud Attempts Blocked",
            "Fraud Attempts Blocked",
            "kpi_fraud_lock.svg",
            val_color="#102C5B",
            val_size=20,
            delta_meas="Blocked Delta Label",
            delta_color_meas="Delta Color Blocked",
            spark_cat_e=P_ENT,
            spark_cat_c="payment_date",
            spark_meas="Fraud Attempts Blocked",
            spark_color="#2878F0",
            spark_vtype="areaChart",
        )
    )

    # Row 2: 3 Charts (y=268, h=278)
    # 1. Failure Trend (x=228, w=584)
    visuals.extend(_section_card("p4r_m1", 228, 268, 584, 278, "Failure Trend", "sec_trend.svg", title_w=260))
    visuals.append(
        _slicer(
            "p4_hdr_period",
            600,
            270,
            200,
            40,
            "Period",
            "india vw_period_options",
            "period_label",
            single_select=True,
            horizontal=True,
            show_header=False,
            z=4000,
            transparent=True,
            hide_header=True,
        )
    )
    visuals.append(
        _line_chart(
            "p4r_m1",
            236,
            314,
            568,
            228,
            P_ENT,
            "payment_date",
            ["Failure Rate", "Pending Rate"],
            z=2000,
            transparent=True,
            show_title=False,
            show_labels=True,
        )
    )

    # 2. Failure Reasons (x=826, w=396)
    visuals.extend(_section_card("p4r_m2", 826, 268, 396, 278, "Failure Reasons", "sec_donut.svg", title_w=300))
    visuals.extend(
        _donut_with_center(
            "p4r_m2",
            834,
            308,
            380,
            230,
            P_ENT,
            "failure_reason",
            "Failed Transactions",
            "Center Label Failure Rate",
            897,
            394,
            102,
            56,
            z=2000,
            center_z=2500,
            center_val_size=10.5,
        )
    )

    # 3. Risk by Payment Method (x=1236, w=396)
    visuals.extend(
        _section_card(
            "p4r_m3",
            1236,
            268,
            396,
            278,
            "Risk by Payment Method",
            "flt_method.svg",
            title_w=300,
        )
    )
    visuals.append(
        _combo_chart(
            "p4r_m3",
            1244,
            308,
            380,
            230,
            P_ENT,
            "payment_method",
            "Failed Transactions",
            "Payment Method Failure Rate",
            z=2000,
            transparent=True,
            show_title=False,
            show_labels=True,
        )
    )

    # Row 3: Bottom Panels (y=556, h=304)
    # 1. Recent Fraud & Failed Transactions (x=228, w=860)
    visuals.extend(
        _section_card(
            "p4r_b1",
            228,
            556,
            860,
            304,
            "Recent Fraud & Failed Transactions",
            "sec_shield_blue.svg",
            title_w=380,
        )
    )
    visuals.append(
        _action_button(
            "p4r_btn_dbops",
            964,
            562,
            3500,
            112,
            28,
            "View All →",
            target_page="p5_dbops",
            bg="#EAF2FE",
            fg="#2878F0",
            size=10,
            bold=True,
            border=False,
            h_align="center",
            radius=6,
            transparent=False,
            hide_header=True,
        )
    )
    visuals.append(
        _table(
            "p4r_b1",
            236,
            596,
            844,
            258,
            "Recent Fraud & Failed Transactions",
            [
                (P_ENT, "payment_ref"),
                (P_ENT, "customer_name"),
                (P_ENT, "amount_inr"),
                (P_ENT, "payment_method"),
                (P_ENT, "status"),
                (P_ENT, "risk_score"),
                (P_ENT, "failure_reason"),
                (P_ENT, "created_at"),
            ],
            cf_cols=["status", "risk_score"],
            filter_config=_period_filter_config("f_period_p4r_b1"),
            sort_col=("col", P_ENT, "created_at"),
            sort_dir="Descending",
            z=3000,
            transparent=True,
            show_title=False,
        )
    )

    # 2. Key Insights 2x2 Grid (x=1102, w=530)
    visuals.extend(_section_card("p4r_ins", 1102, 556, 530, 304, "Key Insights", "sec_lightbulb.svg", title_w=240))
    for vid, x_pos, y_pos, icon_svg, meas in (
        ("p4r_i1", 1114, 600, "ins_trend_green.svg", "Insight Failure Comparison"),
        ("p4r_i2", 1374, 600, "ins_shield_green.svg", "Insight Risky Method"),
        ("p4r_i3", 1114, 732, "ins_pin_red.svg", "Insight Highest Failure State"),
        ("p4r_i4", 1374, 732, "ins_upi_blue.svg", "Insight Success Health"),
    ):
        visuals.extend(_insight_row(vid, x_pos, y_pos, 246, 118, icon_svg, meas, icon_size=36, z=1000))

    visuals.extend(_footer("p4"))
    return ("p4_risk", "Payment Risk & Failure Analysis", visuals)


def build_page_5() -> tuple[str, str, list[dict]]:
    """Build Page 5 (`p5_dbops` — `Database Ops`)."""
    visuals: list[dict] = []
    visuals.extend(_sidebar("p5", "Database Ops"))
    visuals.extend(
        _header(
            "p5",
            "FinPay – Database Operations Monitor",
            "Live SQL Server audit trail and CRUD telemetry.",
            period_mode="none",
        )
    )

    # Row 1: 5 Operational KPI Cards (y=92, h=116)
    for vid, x_pos, width, title, meas, icon_svg, val_color, val_size in (
        ("p5_c1", 228, 270, "Latest Payment Ref", "Latest Payment Ref", "kpi_sql_ref.svg", "#2878F0", 14),
        ("p5_c2", 512, 270, "Latest SQL Operation", "Latest SQL Operation", "kpi_sql_op.svg", "#102C5B", 12),
        ("p5_c3", 796, 270, "INSERT Operations", "SQL Insert Count", "kpi_sql_insert.svg", "#16B978", 22),
        ("p5_c4", 1080, 270, "UPDATE Operations", "SQL Update Count", "kpi_sql_update.svg", "#F5A623", 22),
        ("p5_c5", 1364, 268, "DELETE Operations", "SQL Delete Count", "kpi_sql_delete.svg", "#EA4561", 22),
    ):
        visuals.extend(
            _kpi_tile(
                vid,
                x_pos,
                92,
                width,
                116,
                title,
                meas,
                icon_svg,
                val_color=val_color,
                val_size=val_size,
            )
        )

    # Row 2: Live SQL Audit Table (y=220, h=640)
    visuals.extend(
        _section_card(
            "p5_t1",
            228,
            220,
            1404,
            640,
            "SQL Operations Audit Log (dbo.sql_ops_log • finpay_india)",
            "sec_db_table.svg",
            title_w=540,
        )
    )
    visuals.append(
        _table(
            "p5_t1",
            238,
            260,
            1384,
            592,
            "SQL Operations Audit Log (dbo.sql_ops_log • finpay_india)",
            [
                ("sql_ops_log", "op_id"),
                ("sql_ops_log", "executed_ts"),
                ("sql_ops_log", "op_type"),
                ("sql_ops_log", "target_object"),
                ("sql_ops_log", "rows_affected"),
                ("sql_ops_log", "duration_ms"),
                ("sql_ops_log", "channel"),
                ("sql_ops_log", "sql_snippet"),
            ],
            filter_config=_channel_filter_config("f_channel_p5_t1", "finpay_india"),
            sort_col=("col", "sql_ops_log", "op_id"),
            sort_dir="Descending",
            z=3000,
            transparent=True,
            show_title=False,
        )
    )

    visuals.extend(_footer("p5"))
    return ("p5_dbops", "Database Ops", visuals)
