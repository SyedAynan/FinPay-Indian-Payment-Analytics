"""PBIR page builders for Page 1 (Overview) and Page 2 (Transactions Analytics)."""

from __future__ import annotations

from .components import (
    _action_button,
    _bar_chart,
    _combo_chart,
    _donut_with_center,
    _filled_map,
    _filter_pill,
    _footer,
    _header,
    _image,
    _insight_row,
    _kpi_tile,
    _period_filter_config,
    _section_card,
    _sidebar,
    _slicer,
    _table,
)

P_ENT = "india vw_payment_details"


def build_page_1() -> tuple[str, str, list[dict]]:
    """Build Page 1 (`p1_overview` — `Overview`)."""
    visuals: list[dict] = []
    visuals.extend(_sidebar("p1", "Overview"))
    visuals.extend(
        _header(
            "p1",
            "FinPay – Indian Digital Payment Monitoring & Analytics",
            "Real-Time Insights. Smarter Decisions.",
            period_mode="label",
        )
    )

    # Row 1: 4 KPI Cards (y=90, h=110)
    visuals.extend(
        _kpi_tile(
            "p1_k1",
            228,
            90,
            340,
            110,
            "Total Transactions",
            "Total Transactions",
            "kpi_txns.svg",
            val_color="#102C5B",
            val_size=20,
            delta_meas="Transactions Delta Label",
            delta_color_meas="Delta Color Txns",
            spark_cat_e=P_ENT,
            spark_cat_c="payment_date",
            spark_meas="Total Transactions",
            spark_color="#2878F0",
            spark_vtype="areaChart",
        )
    )
    visuals.extend(
        _kpi_tile(
            "p1_k2",
            582,
            90,
            341,
            110,
            "Total Payment Volume",
            "Total Payment Volume Display",
            "kpi_volume_inr.svg",
            val_color="#102C5B",
            val_size=20,
            delta_meas="Volume Delta Label",
            delta_color_meas="Delta Color Volume",
            spark_cat_e=P_ENT,
            spark_cat_c="payment_date",
            spark_meas="Total Payment Volume",
            spark_color="#16B978",
            spark_vtype="areaChart",
        )
    )
    visuals.extend(
        _kpi_tile(
            "p1_k3",
            937,
            90,
            341,
            110,
            "Approval Rate",
            "Approval Rate",
            "kpi_approval.svg",
            val_color="#102C5B",
            val_size=20,
            delta_meas="Approval Delta Label",
            delta_color_meas="Delta Color Approval",
            spark_cat_e=P_ENT,
            spark_cat_c="payment_date",
            spark_meas="Approval Rate",
            spark_color="#7C5DFA",
            spark_vtype="areaChart",
        )
    )
    visuals.extend(
        _kpi_tile(
            "p1_k4",
            1292,
            90,
            340,
            110,
            "Failed Transactions",
            "Failure Rate",
            "kpi_failed.svg",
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

    # Row 2: 3 Middle Analytical Cards (y=212, h=332)
    # 1. Payment Trend (x=228, w=564)
    visuals.extend(_section_card("p1_m1", 228, 212, 564, 332, "Payment Trend", "sec_trend.svg", title_w=260))
    visuals.append(
        _slicer(
            "p1_hdr_period",
            580,
            216,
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
        _combo_chart(
            "p1_m1",
            236,
            260,
            548,
            278,
            P_ENT,
            "payment_date",
            "Total Payment Volume",
            "Total Transactions",
            z=2000,
            transparent=True,
            show_title=False,
            show_labels=True,
        )
    )

    # 2. Payment Methods Donut + Center Label (x=806, w=350)
    visuals.extend(_section_card("p1_m2", 806, 212, 350, 332, "Payment Methods", "sec_donut.svg", title_w=290))
    visuals.extend(
        _donut_with_center(
            "p1_m2",
            814,
            256,
            334,
            282,
            P_ENT,
            "payment_method",
            "Total Payment Volume",
            "Center Label Total Volume",
            871,
            369,
            86,
            56,
            z=2000,
            center_z=2500,
        )
    )

    # 3. India – Statewise Performance (x=1170, w=462)
    visuals.extend(
        _section_card(
            "p1_map",
            1170,
            212,
            462,
            332,
            "India – Statewise Performance",
            "sec_map_pin.svg",
            title_w=280,
        )
    )
    visuals.append(
        _action_button(
            "p1_btn_merch",
            1500,
            220,
            3500,
            120,
            28,
            "State Details →",
            target_page="p3_merch",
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
    visuals.append(
        _filled_map(
            "p1_m3",
            1178,
            256,
            228,
            282,
            P_ENT,
            "region_state_india",
            "Regional Payment Volume",
            z=2000,
            transparent=True,
            show_title=False,
        )
    )
    visuals.append(
        _bar_chart(
            "p1_m4",
            1410,
            256,
            214,
            282,
            P_ENT,
            "region_state",
            "State Share %",
            vtype="clusteredBarChart",
            z=2000,
            transparent=True,
            show_title=False,
            show_labels=True,
            color="#2878F0",
        )
    )

    # Row 3: Bottom Panels (y=556, h=304)
    # 1. Recent Transactions (x=228, w=860)
    visuals.extend(_section_card("p1_b1", 228, 556, 860, 304, "Recent Transactions", "sec_bolt.svg", title_w=300))
    visuals.append(
        _action_button(
            "p1_btn_txns",
            964,
            562,
            3500,
            112,
            28,
            "View All →",
            target_page="p2_txns",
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
            "p1_b1",
            236,
            596,
            844,
            258,
            "Recent Transactions",
            [
                (P_ENT, "payment_ref"),
                (P_ENT, "customer_name"),
                (P_ENT, "amount_inr"),
                (P_ENT, "payment_method"),
                (P_ENT, "status"),
                (P_ENT, "region_state"),
                (P_ENT, "created_at"),
            ],
            cf_cols=["status"],
            filter_config=_period_filter_config("f_period_p1_b1"),
            sort_col=("col", P_ENT, "created_at"),
            sort_dir="Descending",
            z=3000,
            transparent=True,
            show_title=False,
        )
    )

    # 2. Key Insights (x=1102, w=530)
    visuals.extend(_section_card("p1_ins", 1102, 556, 530, 304, "Key Insights", "sec_lightbulb.svg", title_w=200))
    visuals.append(
        _action_button(
            "p1_btn_risk",
            1492,
            562,
            3500,
            126,
            28,
            "Risk Monitor →",
            target_page="p4_risk",
            bg="#FEE2E2",
            fg="#EA4561",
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
        ("p1_i1", 596, "ins_trend_green.svg", "Insight Volume Summary"),
        ("p1_i2", 661, "ins_upi_blue.svg", "Insight Top Method"),
        ("p1_i3", 726, "ins_warn_amber.svg", "Insight Failure Health"),
        ("p1_i4", 791, "ins_trophy_purple.svg", "Insight Top Region"),
    ):
        visuals.extend(_insight_row(vid, 1116, y_pos, 388, 62, icon_svg, meas, icon_size=34, z=1000))
    visuals.append(_image("p1_upi_img", 1512, 632, 1000, 110, 168, "upi_phone_graphic.svg", hide_header=True))

    visuals.extend(_footer("p1"))
    return ("p1_overview", "Overview", visuals)


def build_page_2() -> tuple[str, str, list[dict]]:
    """Build Page 2 (`p2_txns` — `Transactions Analytics`)."""
    visuals: list[dict] = []
    visuals.extend(_sidebar("p2", "Transactions"))
    visuals.extend(
        _header(
            "p2",
            "FinPay – Transactions Analytics",
            "Explore payment transactions and performance metrics.",
            period_mode="label",
        )
    )

    # Top Filter Strip (y=86, h=58)
    for vid, x_pos, title, entity, col, icon_svg in (
        ("p2_s1", 228, "Date Range", "india dim_date", "full_date", "icon_calendar.svg"),
        ("p2_s2", 464, "Payment Method", P_ENT, "payment_method", "flt_method.svg"),
        ("p2_s3", 700, "Merchant", P_ENT, "merchant_name", "flt_merchant.svg"),
        ("p2_s4", 936, "Gateway", P_ENT, "gateway_name", "flt_gateway.svg"),
        ("p2_s5", 1172, "Region", P_ENT, "region_state", "sec_map_pin.svg"),
        ("p2_s6", 1408, "Status", P_ENT, "status", "flt_check.svg"),
    ):
        visuals.extend(_filter_pill(vid, x_pos, 86, 224, 58, title, entity, col, icon_svg))

    # Row 1: 4 KPI Cards (y=154, h=104)
    visuals.extend(
        _kpi_tile(
            "p2_k1",
            228,
            154,
            340,
            104,
            "Total Transactions",
            "Total Transactions",
            "kpi_txns_swap.svg",
            val_color="#102C5B",
            val_size=20,
            delta_meas="Transactions Delta Label",
            delta_color_meas="Delta Color Txns",
            spark_cat_e=P_ENT,
            spark_cat_c="payment_date",
            spark_meas="Total Transactions",
            spark_color="#2878F0",
            spark_vtype="areaChart",
        )
    )
    visuals.extend(
        _kpi_tile(
            "p2_k2",
            582,
            154,
            341,
            104,
            "Total Payment Volume",
            "Total Payment Volume Display",
            "kpi_volume_inr.svg",
            val_color="#102C5B",
            val_size=20,
            delta_meas="Volume Delta Label",
            delta_color_meas="Delta Color Volume",
            spark_cat_e=P_ENT,
            spark_cat_c="payment_date",
            spark_meas="Total Payment Volume",
            spark_color="#16B978",
            spark_vtype="areaChart",
        )
    )
    visuals.extend(
        _kpi_tile(
            "p2_k3",
            937,
            154,
            341,
            104,
            "Approval Rate",
            "Approval Rate",
            "kpi_approval.svg",
            val_color="#102C5B",
            val_size=20,
            delta_meas="Approval Delta Label",
            delta_color_meas="Delta Color Approval",
            spark_cat_e=P_ENT,
            spark_cat_c="payment_date",
            spark_meas="Approval Rate",
            spark_color="#7C5DFA",
            spark_vtype="areaChart",
        )
    )
    visuals.extend(
        _kpi_tile(
            "p2_k4",
            1292,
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

    # Row 2: 3 Charts (y=268, h=278)
    # 1. Transaction Trend (x=228, w=584)
    visuals.extend(_section_card("p2_m1", 228, 268, 584, 278, "Transaction Trend", "sec_trend.svg", title_w=260))
    visuals.append(
        _slicer(
            "p2_hdr_period",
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
        _combo_chart(
            "p2_m1",
            236,
            314,
            568,
            228,
            P_ENT,
            "payment_date",
            "Total Payment Volume",
            "Total Transactions",
            z=2000,
            transparent=True,
            show_title=False,
            show_labels=True,
        )
    )

    # 2. Payment Status Distribution (x=826, w=396)
    visuals.extend(
        _section_card(
            "p2_m2",
            826,
            268,
            396,
            278,
            "Payment Status Distribution",
            "sec_donut.svg",
            title_w=320,
        )
    )
    visuals.extend(
        _donut_with_center(
            "p2_m2",
            834,
            308,
            380,
            230,
            P_ENT,
            "status",
            "Total Transactions",
            "Center Label Txn Count",
            905,
            395,
            86,
            56,
            z=2000,
            center_z=2500,
        )
    )

    # 3. Payment Methods (x=1236, w=396)
    visuals.extend(_section_card("p2_m3", 1236, 268, 396, 278, "Payment Methods", "flt_method.svg", title_w=320))
    visuals.extend(
        _donut_with_center(
            "p2_m3",
            1244,
            308,
            380,
            230,
            P_ENT,
            "payment_method",
            "Total Payment Volume",
            "Center Label Volume",
            1315,
            395,
            86,
            56,
            z=2000,
            center_z=2500,
        )
    )

    # Row 3: Bottom Panels (y=556, h=304)
    # 1. Recent Transactions (x=228, w=860)
    visuals.extend(_section_card("p2_b1", 228, 556, 860, 304, "Recent Transactions", "flt_method.svg", title_w=300))
    visuals.append(
        _table(
            "p2_b1",
            236,
            596,
            844,
            258,
            "Recent Transactions",
            [
                (P_ENT, "payment_ref"),
                (P_ENT, "customer_name"),
                (P_ENT, "amount_inr"),
                (P_ENT, "payment_method"),
                (P_ENT, "status"),
                (P_ENT, "risk_score"),
                (P_ENT, "region_state"),
                (P_ENT, "created_at"),
            ],
            cf_cols=["status", "risk_score"],
            filter_config=_period_filter_config("f_period_p2_b1"),
            sort_col=("col", P_ENT, "created_at"),
            sort_dir="Descending",
            z=3000,
            transparent=True,
            show_title=False,
        )
    )

    # 2. Key Insights (x=1102, w=530)
    visuals.extend(_section_card("p2_ins", 1102, 556, 530, 304, "Key Insights", "sec_lightbulb.svg", title_w=200))
    visuals.append(
        _action_button(
            "p2_btn_risk",
            1492,
            562,
            3500,
            126,
            28,
            "Risk Analysis →",
            target_page="p4_risk",
            bg="#FEE2E2",
            fg="#EA4561",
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
        ("p2_i1", 596, "ins_trend_green.svg", "Insight Volume Summary"),
        ("p2_i2", 661, "ins_upi_blue.svg", "Insight Top Method"),
        ("p2_i3", 726, "ins_warn_amber.svg", "Insight Failure Health"),
        ("p2_i4", 791, "ins_trophy_purple.svg", "Insight Top Region"),
    ):
        visuals.extend(_insight_row(vid, 1116, y_pos, 388, 62, icon_svg, meas, icon_size=34, z=1000))
    visuals.append(_image("p2_upi_img", 1512, 632, 1000, 110, 168, "upi_phone_graphic.svg", hide_header=True))

    visuals.extend(_footer("p2"))
    return ("p2_txns", "Transactions Analytics", visuals)
