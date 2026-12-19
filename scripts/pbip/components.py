"""PBIR visualContainer/1.3.0 component builders for FinPay_Dashboard.Report."""

from __future__ import annotations

VISUAL_SCHEMA = "https://developer.microsoft.com/json-schemas/fabric/item/report/definition/visualContainer/1.3.0/schema.json"
PAGE_SCHEMA = "https://developer.microsoft.com/json-schemas/fabric/item/report/definition/page/1.3.0/schema.json"


def _col(entity: str, prop: str) -> dict:
    return {"Column": {"Expression": {"SourceRef": {"Entity": entity}}, "Property": prop}}


def _meas(prop: str) -> dict:
    return {"Measure": {"Expression": {"SourceRef": {"Entity": "_Measures"}}, "Property": prop}}


def _lit(value: str) -> dict:
    return {"expr": {"Literal": {"Value": value}}}


def _solid(hex_color: str) -> dict:
    return {"solid": {"color": _lit(f"'{hex_color}'")}}


def _solid_meas(meas_name: str) -> dict:
    return {"solid": {"color": {"expr": _meas(meas_name)}}}


def _period_filter_config(fid: str) -> dict:
    return {
        "filters": [
            {
                "name": fid,
                "field": _meas("Is In Selected Period"),
                "type": "Advanced",
                "filter": {
                    "Version": 2,
                    "From": [{"Name": "m", "Entity": "_Measures", "Type": 0}],
                    "Where": [
                        {
                            "Condition": {
                                "Comparison": {
                                    "ComparisonKind": 0,
                                    "Left": {
                                        "Measure": {
                                            "Expression": {"SourceRef": {"Source": "m"}},
                                            "Property": "Is In Selected Period",
                                        }
                                    },
                                    "Right": {"Literal": {"Value": "1L"}},
                                }
                            }
                        }
                    ],
                },
                "isHiddenInViewMode": True,
            }
        ]
    }


def _channel_filter_config(fid: str, channel_val: str = "finpay_india") -> dict:
    return {
        "filters": [
            {
                "name": fid,
                "field": _col("sql_ops_log", "channel"),
                "type": "Advanced",
                "filter": {
                    "Version": 2,
                    "From": [{"Name": "s", "Entity": "sql_ops_log", "Type": 0}],
                    "Where": [
                        {
                            "Condition": {
                                "Comparison": {
                                    "ComparisonKind": 0,
                                    "Left": {
                                        "Column": {
                                            "Expression": {"SourceRef": {"Source": "s"}},
                                            "Property": "channel",
                                        }
                                    },
                                    "Right": {"Literal": {"Value": f"'{channel_val}'"}},
                                }
                            }
                        }
                    ],
                },
                "isHiddenInViewMode": True,
            }
        ]
    }


def _container_objects(
    *,
    transparent: bool = False,
    bg: str = "#FFFFFF",
    border: bool = True,
    border_color: str = "#E1EAF5",
    show_title: bool = False,
    title: str = "",
    title_color: str = "#102C5B",
    title_size: float = 11.0,
    hide_header: bool = True,
) -> dict:
    vco: dict = {}
    if transparent:
        vco["background"] = [{"properties": {"show": _lit("false")}}]
        vco["border"] = [{"properties": {"show": _lit("false")}}]
    else:
        vco["background"] = [{"properties": {"show": _lit("true"), "color": _solid(bg)}}]
        vco["border"] = [
            {
                "properties": {
                    "show": _lit("true" if border else "false"),
                    "color": _solid(border_color),
                }
            }
        ]
    if show_title:
        vco["title"] = [
            {
                "properties": {
                    "show": _lit("true"),
                    "text": _lit(f"'{title}'"),
                    "fontColor": _solid(title_color),
                    "fontSize": _lit(f"{title_size}D"),
                }
            }
        ]
    else:
        vco["title"] = [{"properties": {"show": _lit("false")}}]
    if hide_header:
        vco["visualHeader"] = [{"properties": {"show": _lit("false")}}]
    return vco


def _textbox(
    vid: str,
    x: int,
    y: int,
    z: int,
    w: int,
    h: int,
    text: str,
    bg: str = "#FFFFFF",
    fg: str = "#102C5B",
    size: str = "11px",
    bold: bool = False,
    border: bool = True,
    transparent: bool = False,
    hide_header: bool = True,
    paragraphs: list[tuple[str, str, str, bool]] | None = None,
) -> dict:
    if paragraphs is not None:
        para_objs = []
        for p_text, p_size, p_fg, p_bold in paragraphs:
            run: dict = {
                "value": p_text,
                "textStyle": {"color": p_fg, "fontSize": p_size, "fontFamily": "Segoe UI"},
            }
            if p_bold:
                run["textStyle"]["fontWeight"] = "bold"
            para_objs.append({"textRuns": [run]})
    else:
        run = {"value": text, "textStyle": {"color": fg, "fontSize": size, "fontFamily": "Segoe UI"}}
        if bold:
            run["textStyle"]["fontWeight"] = "bold"
        para_objs = [{"textRuns": [run]}]

    return {
        "$schema": VISUAL_SCHEMA,
        "name": vid,
        "position": {"x": x, "y": y, "z": z, "height": h, "width": w},
        "visual": {
            "visualType": "textbox",
            "objects": {"general": [{"properties": {"paragraphs": para_objs}}]},
            "visualContainerObjects": _container_objects(
                transparent=transparent,
                bg=bg,
                border=border,
                show_title=False,
                hide_header=hide_header,
            ),
        },
    }


def _image(
    vid: str,
    x: int,
    y: int,
    z: int,
    w: int,
    h: int,
    item_name: str,
    scaling: str = "Fit",
    hide_header: bool = True,
) -> dict:
    vco: dict = {
        "background": [{"properties": {"show": _lit("false")}}],
        "border": [{"properties": {"show": _lit("false")}}],
    }
    if hide_header:
        vco["visualHeader"] = [{"properties": {"show": _lit("false")}}]
    return {
        "$schema": VISUAL_SCHEMA,
        "name": vid,
        "position": {"x": x, "y": y, "z": z, "height": h, "width": w},
        "visual": {
            "visualType": "image",
            "objects": {
                "general": [
                    {
                        "properties": {
                            "imageUrl": {
                                "expr": {
                                    "ResourcePackageItem": {
                                        "PackageName": "RegisteredResources",
                                        "PackageType": 1,
                                        "ItemName": item_name,
                                    }
                                }
                            }
                        }
                    }
                ],
                "imageScaling": [
                    {"properties": {"imageScalingType": _lit(f"'{scaling}'")}}
                ],
            },
            "visualContainerObjects": vco,
        },
    }


def _card(
    vid: str,
    x: int,
    y: int,
    w: int,
    h: int,
    title: str,
    meas: str,
    val_color: str = "#102C5B",
    bg: str = "#FFFFFF",
    val_size: float = 24,
    z: int = 1000,
    transparent: bool = False,
    show_title: bool = True,
    title_size: float = 9.5,
    val_color_meas: str | None = None,
    hide_header: bool = True,
) -> dict:
    label_color = _solid_meas(val_color_meas) if val_color_meas else _solid(val_color)
    return {
        "$schema": VISUAL_SCHEMA,
        "name": vid,
        "position": {"x": x, "y": y, "z": z, "height": h, "width": w},
        "visual": {
            "visualType": "card",
            "query": {"queryState": {"Values": {"projections": [{"field": _meas(meas), "queryRef": f"_Measures.{meas}"}]}}},
            "objects": {
                "labels": [
                    {
                        "properties": {
                            "color": label_color,
                            "fontSize": _lit(f"{val_size}D"),
                        }
                    }
                ],
                "categoryLabels": [{"properties": {"show": _lit("false")}}],
            },
            "visualContainerObjects": _container_objects(
                transparent=transparent,
                bg=bg,
                border=not transparent,
                show_title=show_title,
                title=title,
                title_color="#6B7A90",
                title_size=title_size,
                hide_header=hide_header,
            ),
        },
    }


def _action_button(
    vid: str,
    x: int,
    y: int,
    z: int,
    w: int,
    h: int,
    text: str,
    target_page: str,
    bg: str = "#FFFFFF",
    fg: str = "#6B7A90",
    size: int = 11,
    bold: bool = False,
    border: bool = False,
    border_color: str = "#E1EAF5",
    h_align: str = "left",
    radius: int = 8,
    transparent: bool = False,
    hide_header: bool = True,
) -> dict:
    vco = _container_objects(
        transparent=True,
        show_title=False,
        hide_header=hide_header,
    )
    vco["visualLink"] = [
        {
            "properties": {
                "show": _lit("true"),
                "type": _lit("'PageNavigation'"),
                "navigationSection": _lit(f"'{target_page}'"),
            }
        }
    ]
    fill_objs: list[dict] = [{"properties": {"show": _lit("false" if transparent else "true")}}]
    if not transparent:
        fill_objs.append(
            {
                "properties": {
                    "fillColor": _solid(bg),
                    "transparency": _lit("0D"),
                },
                "selector": {"id": "default"},
            }
        )

    return {
        "$schema": VISUAL_SCHEMA,
        "name": vid,
        "position": {"x": x, "y": y, "z": z, "height": h, "width": w},
        "visual": {
            "visualType": "actionButton",
            "drillFilterOtherVisuals": True,
            "objects": {
                "icon": [{"properties": {"show": _lit("false")}}],
                "text": [
                    {"properties": {"show": _lit("true")}},
                    {
                        "properties": {
                            "text": _lit(f"'{text}'"),
                            "fontColor": _solid(fg),
                            "fontSize": _lit(f"{size}D"),
                            "fontFamily": _lit("'Segoe UI'"),
                            "bold": _lit("true" if bold else "false"),
                            "horizontalAlignment": _lit(f"'{h_align}'"),
                            "verticalAlignment": _lit("'middle'"),
                        },
                        "selector": {"id": "default"},
                    },
                ],
                "fill": fill_objs,
                "outline": [
                    {"properties": {"show": _lit("true" if border else "false")}},
                    {
                        "properties": {
                            "lineColor": _solid(border_color),
                            "weight": _lit("1D"),
                            "roundEdge": _lit(f"{radius}D"),
                        },
                        "selector": {"id": "default"},
                    },
                ],
            },
            "visualContainerObjects": vco,
        },
    }


def _slicer(
    vid: str,
    x: int,
    y: int,
    w: int,
    h: int,
    title: str,
    e: str,
    c: str,
    single_select: bool = False,
    horizontal: bool = False,
    dropdown: bool = False,
    show_header: bool = True,
    header_size: float = 9.0,
    z: int = 4000,
    transparent: bool = True,
    hide_header: bool = True,
) -> dict:
    objs: dict = {}
    if dropdown:
        objs["data"] = [{"properties": {"mode": _lit("'Dropdown'")}}]
    elif single_select or horizontal:
        objs["data"] = [{"properties": {"mode": _lit("'Basic'")}}]

    if single_select:
        objs["selection"] = [{"properties": {"singleSelect": _lit("true")}}]
    if horizontal:
        objs["general"] = [{"properties": {"orientation": _lit("1D")}}]

    if show_header:
        objs["header"] = [
            {
                "properties": {
                    "show": _lit("true"),
                    "text": _lit(f"'{title}'"),
                    "fontSize": _lit(f"{header_size}D"),
                    "fontColor": _solid("#6B7A90"),
                }
            }
        ]
    else:
        objs["header"] = [{"properties": {"show": _lit("false")}}]

    visual_obj: dict = {
        "visualType": "slicer",
        "query": {"queryState": {"Values": {"projections": [{"field": _col(e, c), "queryRef": f"{e}.{c}"}]}}},
        "objects": objs,
        "visualContainerObjects": _container_objects(
            transparent=transparent,
            bg="#FFFFFF",
            border=not transparent,
            show_title=False,
            hide_header=hide_header,
        ),
    }
    return {
        "$schema": VISUAL_SCHEMA,
        "name": vid,
        "position": {"x": x, "y": y, "z": z, "height": h, "width": w},
        "visual": visual_obj,
    }


def _sparkline(
    vid: str,
    x: int,
    y: int,
    w: int,
    h: int,
    cat_e: str,
    cat_c: str,
    meas: str,
    accent_color: str = "#2878F0",
    vtype: str = "areaChart",
    z: int = 1000,
) -> dict:
    return {
        "$schema": VISUAL_SCHEMA,
        "name": vid,
        "position": {"x": x, "y": y, "z": z, "height": h, "width": w},
        "visual": {
            "visualType": vtype,
            "query": {
                "queryState": {
                    "Category": {"projections": [{"field": _col(cat_e, cat_c), "queryRef": f"{cat_e}.{cat_c}"}]},
                    "Y": {"projections": [{"field": _meas(meas), "queryRef": f"_Measures.{meas}"}]},
                }
            },
            "objects": {
                "categoryAxis": [{"properties": {"show": _lit("false")}}],
                "valueAxis": [{"properties": {"show": _lit("false")}}],
                "legend": [{"properties": {"show": _lit("false")}}],
                "labels": [{"properties": {"show": _lit("false")}}],
                "dataPoint": [{"properties": {"fill": _solid(accent_color)}}],
            },
            "visualContainerObjects": _container_objects(
                transparent=True,
                show_title=False,
                hide_header=True,
            ),
        },
    }


def _kpi_tile(
    vid: str,
    x: int,
    y: int,
    w: int,
    h: int,
    title: str,
    meas: str,
    icon_svg: str,
    *,
    val_color: str = "#102C5B",
    val_size: float = 20,
    delta_meas: str | None = None,
    delta_color: str = "#16B978",
    delta_color_meas: str | None = None,
    spark_cat_e: str = "india vw_payment_details",
    spark_cat_c: str = "payment_date",
    spark_meas: str | None = None,
    spark_color: str = "#2878F0",
    spark_vtype: str = "areaChart",
) -> list[dict]:
    """Build a layered KPI tile (backdrop *_bg, icon *_ico, hero *_val, optional *_delta)."""
    bg = _textbox(f"{vid}_bg", x, y, 500, w, h, "", bg="#FFFFFF", border=True, hide_header=True)
    if delta_meas is None:
        ico = _image(f"{vid}_ico", x + 12, y + 36, 1000, 44, 44, icon_svg, hide_header=True)
        card = _card(
            vid,
            x + 64,
            y + 10,
            w - 74,
            h - 20,
            title,
            meas,
            val_color=val_color,
            val_size=val_size,
            z=1000,
            transparent=True,
            show_title=True,
            title_size=9.5,
            hide_header=True,
        )
        return [bg, ico, card]

    ico = _image(f"{vid}_ico", x + 12, y + 28, 1000, 46, 46, icon_svg, hide_header=True)
    val_card = _card(
        f"{vid}_val",
        x + 66,
        y + 6,
        w - 76,
        54,
        title,
        meas,
        val_color=val_color,
        val_size=val_size,
        z=1000,
        transparent=True,
        show_title=True,
        title_size=9.5,
        hide_header=True,
    )
    out = [
        bg,
        ico,
        val_card,
        _card(
            f"{vid}_delta",
            x + 66,
            y + 64,
            w - 76,
            34,
            "",
            delta_meas,
            val_color=delta_color,
            val_size=9.5,
            z=1000,
            transparent=True,
            show_title=False,
            val_color_meas=delta_color_meas,
            hide_header=True,
        ),
    ]
    return out


def _donut_with_center(
    vid: str,
    x: int,
    y: int,
    w: int,
    h: int,
    cat_e: str,
    cat_c: str,
    meas: str,
    center_meas: str,
    center_x: int,
    center_y: int,
    center_w: int = 86,
    center_h: int = 56,
    z: int = 2000,
    center_z: int = 2500,
    center_val_size: float = 10.5,
) -> list[dict]:
    donut = {
        "$schema": VISUAL_SCHEMA,
        "name": vid,
        "position": {"x": x, "y": y, "z": z, "height": h, "width": w},
        "visual": {
            "visualType": "donutChart",
            "query": {
                "queryState": {
                    "Category": {"projections": [{"field": _col(cat_e, cat_c), "queryRef": f"{cat_e}.{cat_c}"}]},
                    "Y": {"projections": [{"field": _meas(meas), "queryRef": f"_Measures.{meas}"}]},
                }
            },
            "objects": {
                "legend": [{"properties": {"show": _lit("true"), "position": _lit("'RightCenter'")}}],
                "labels": [{"properties": {"show": _lit("true"), "labelStyle": _lit("'Percent of total'")}}],
            },
            "visualContainerObjects": _container_objects(
                transparent=True,
                show_title=False,
                hide_header=True,
            ),
        },
    }
    center = _card(
        f"{vid}_center",
        center_x,
        center_y,
        center_w,
        center_h,
        "",
        center_meas,
        val_color="#102C5B",
        val_size=center_val_size,
        z=center_z,
        transparent=True,
        show_title=False,
        hide_header=True,
    )
    return [donut, center]


def _insight_row(
    vid: str,
    x: int,
    y: int,
    w: int,
    h: int,
    icon_svg: str,
    meas: str,
    icon_size: int = 34,
    z: int = 1000,
) -> list[dict]:
    """Wrapping 1-column tableEx insight row with soft rounded backdrop and left SVG badge."""
    bg = _textbox(f"{vid}_bg", x, y, 600, w, h, "", bg="#F5F9FF", border=False, hide_header=True)
    ico = _image(
        f"{vid}_ico",
        x + 8,
        y + (h - icon_size) // 2,
        z,
        icon_size,
        icon_size,
        icon_svg,
        hide_header=True,
    )
    tbl = {
        "$schema": VISUAL_SCHEMA,
        "name": vid,
        "position": {"x": x + icon_size + 10, "y": y + 1, "z": z, "height": h - 2, "width": w - icon_size - 12},
        "visual": {
            "visualType": "tableEx",
            "query": {
                "queryState": {
                    "Values": {
                        "projections": [
                            {
                                "field": _meas(meas),
                                "queryRef": f"_Measures.{meas}",
                                "displayName": meas.removeprefix("Insight "),
                            }
                        ]
                    }
                }
            },
            "objects": {
                "columnHeaders": [
                    {
                        "properties": {
                            "show": _lit("false"),
                            "fontSize": _lit("8.5D"),
                            "fontColor": _solid("#6B7A90"),
                            "wordWrap": _lit("false"),
                        }
                    }
                ],
                "total": [{"properties": {"totals": _lit("false")}}],
                "grid": [
                    {
                        "properties": {
                            "gridVertical": _lit("false"),
                            "gridHorizontal": _lit("false"),
                            "outlineWeight": _lit("0D"),
                            "rowPadding": _lit("0D"),
                        }
                    }
                ],
                "values": [
                    {
                        "properties": {
                            "wordWrap": _lit("true"),
                            "fontColor": _solid("#102C5B"),
                            "fontSize": _lit("8.5D"),
                            "backColor": _solid("#F5F9FF"),
                        }
                    }
                ],
            },
            "visualContainerObjects": _container_objects(
                transparent=True,
                show_title=False,
                hide_header=True,
            ),
        },
    }
    return [bg, ico, tbl]


def _combo_chart(
    vid: str,
    x: int,
    y: int,
    w: int,
    h: int,
    cat_e: str,
    cat_c: str,
    col_meas: str,
    line_meas: str,
    *,
    z: int = 2000,
    transparent: bool = True,
    show_title: bool = False,
    title: str = "",
    show_labels: bool = False,
) -> dict:
    objs: dict = {
        "valueAxis": [{"properties": {"show": _lit("true")}}],
        "y2Axis": [{"properties": {"show": _lit("true")}}],
        "legend": [{"properties": {"show": _lit("true"), "position": _lit("'Top'")}}],
    }
    if show_labels:
        objs["labels"] = [{"properties": {"show": _lit("true")}}]
    return {
        "$schema": VISUAL_SCHEMA,
        "name": vid,
        "position": {"x": x, "y": y, "z": z, "height": h, "width": w},
        "visual": {
            "visualType": "lineClusteredColumnComboChart",
            "query": {
                "queryState": {
                    "Category": {"projections": [{"field": _col(cat_e, cat_c), "queryRef": f"{cat_e}.{cat_c}"}]},
                    "Y": {"projections": [{"field": _meas(col_meas), "queryRef": f"_Measures.{col_meas}"}]},
                    "Y2": {"projections": [{"field": _meas(line_meas), "queryRef": f"_Measures.{line_meas}"}]},
                }
            },
            "objects": objs,
            "visualContainerObjects": _container_objects(
                transparent=transparent,
                show_title=show_title,
                title=title,
                hide_header=True,
            ),
        },
    }


def _line_chart(
    vid: str,
    x: int,
    y: int,
    w: int,
    h: int,
    cat_e: str,
    cat_c: str,
    meas_list: list[str],
    *,
    z: int = 2000,
    transparent: bool = True,
    show_title: bool = False,
    title: str = "",
    show_labels: bool = True,
) -> dict:
    y_projs = [{"field": _meas(m), "queryRef": f"_Measures.{m}"} for m in meas_list]
    objs: dict = {
        "legend": [{"properties": {"show": _lit("true"), "position": _lit("'Top'")}}],
    }
    if show_labels:
        objs["labels"] = [{"properties": {"show": _lit("true")}}]
    return {
        "$schema": VISUAL_SCHEMA,
        "name": vid,
        "position": {"x": x, "y": y, "z": z, "height": h, "width": w},
        "visual": {
            "visualType": "lineChart",
            "query": {
                "queryState": {
                    "Category": {"projections": [{"field": _col(cat_e, cat_c), "queryRef": f"{cat_e}.{cat_c}"}]},
                    "Y": {"projections": y_projs},
                }
            },
            "objects": objs,
            "visualContainerObjects": _container_objects(
                transparent=transparent,
                show_title=show_title,
                title=title,
                hide_header=True,
            ),
        },
    }


def _bar_chart(
    vid: str,
    x: int,
    y: int,
    w: int,
    h: int,
    cat_e: str,
    cat_c: str,
    meas: str,
    *,
    vtype: str = "clusteredBarChart",
    z: int = 2000,
    transparent: bool = True,
    show_title: bool = False,
    title: str = "",
    show_labels: bool = True,
    color: str = "#2878F0",
) -> dict:
    objs: dict = {
        "dataPoint": [{"properties": {"fill": _solid(color)}}],
        "legend": [{"properties": {"show": _lit("false")}}],
    }
    if show_labels:
        objs["labels"] = [{"properties": {"show": _lit("true")}}]
    return {
        "$schema": VISUAL_SCHEMA,
        "name": vid,
        "position": {"x": x, "y": y, "z": z, "height": h, "width": w},
        "visual": {
            "visualType": vtype,
            "query": {
                "queryState": {
                    "Category": {"projections": [{"field": _col(cat_e, cat_c), "queryRef": f"{cat_e}.{cat_c}"}]},
                    "Y": {"projections": [{"field": _meas(meas), "queryRef": f"_Measures.{meas}"}]},
                }
            },
            "objects": objs,
            "visualContainerObjects": _container_objects(
                transparent=transparent,
                show_title=show_title,
                title=title,
                hide_header=True,
            ),
        },
    }


def _filled_map(
    vid: str,
    x: int,
    y: int,
    w: int,
    h: int,
    cat_e: str,
    cat_c: str,
    meas: str,
    *,
    z: int = 2000,
    transparent: bool = True,
    show_title: bool = False,
    title: str = "",
) -> dict:
    return {
        "$schema": VISUAL_SCHEMA,
        "name": vid,
        "position": {"x": x, "y": y, "z": z, "height": h, "width": w},
        "visual": {
            "visualType": "filledMap",
            "query": {
                "queryState": {
                    "Category": {"projections": [{"field": _col(cat_e, cat_c), "queryRef": f"{cat_e}.{cat_c}"}]},
                    "Y": {"projections": [{"field": _meas(meas), "queryRef": f"_Measures.{meas}"}]},
                }
            },
            "visualContainerObjects": _container_objects(
                transparent=transparent,
                show_title=show_title,
                title=title,
                hide_header=True,
            ),
        },
    }


def _table(
    vid: str,
    x: int,
    y: int,
    w: int,
    h: int,
    title: str,
    cols: list[tuple[str, str] | tuple[str, str, str]],
    cf_cols: list[str] | None = None,
    filter_config: dict | None = None,
    *,
    sort_col: tuple[str, str, str] | None = None,
    sort_dir: str = "Descending",
    z: int = 3000,
    transparent: bool = True,
    show_title: bool = False,
    state_share_cf: bool = False,
    display_names: dict[str, str] | None = None,
) -> dict:
    projs: list[dict] = []
    col_set: set[tuple[str, str]] = set()
    meas_set: set[str] = set()
    for item in cols:
        if len(item) == 2:
            e, c = item
            qref = f"{e}.{c}"
            proj: dict = {"field": _col(e, c), "queryRef": qref}
            col_set.add((e, c))
        else:
            kind, e, c = item
            if kind == "meas":
                qref = f"_Measures.{c}"
                proj = {"field": _meas(c), "queryRef": qref}
                meas_set.add(c)
            else:
                qref = f"{e}.{c}"
                proj = {"field": _col(e, c), "queryRef": qref}
                col_set.add((e, c))
        if display_names and qref in display_names:
            proj["displayName"] = display_names[qref]
        projs.append(proj)

    query_obj: dict = {"queryState": {"Values": {"projections": projs}}}
    if sort_col is not None:
        skind, se, sc = sort_col
        sfield = _meas(sc) if skind == "meas" else _col(se, sc)
        query_obj["sortDefinition"] = {"sort": [{"field": sfield, "direction": sort_dir}]}

    visual_obj: dict = {
        "visualType": "tableEx",
        "query": query_obj,
        "visualContainerObjects": _container_objects(
            transparent=transparent,
            show_title=show_title,
            title=title,
            hide_header=True,
        ),
    }

    val_rules: list[dict] = []
    if cf_cols:
        if "status" in cf_cols and ("india vw_payment_details", "status") in col_set:
            val_rules.append(
                {
                    "properties": {
                        "fontColor": _solid_meas("Status Color"),
                        "backColor": _solid_meas("Status Bg Color"),
                    },
                    "selector": {
                        "data": [{"dataViewWildcard": {"matchingOption": 1}}],
                        "metadata": "india vw_payment_details.status",
                    },
                }
            )
        if "risk_score" in cf_cols and ("india vw_payment_details", "risk_score") in col_set:
            val_rules.append(
                {
                    "properties": {
                        "fontColor": _solid_meas("Risk Score Color"),
                        "backColor": _solid_meas("Risk Score Bg Color"),
                    },
                    "selector": {
                        "data": [{"dataViewWildcard": {"matchingOption": 1}}],
                        "metadata": "india vw_payment_details.risk_score",
                    },
                }
            )
    if state_share_cf and "State Share %" in meas_set:
        val_rules.append(
            {
                "properties": {
                    "backColor": _solid_meas("State Share Bg Color"),
                },
                "selector": {
                    "data": [{"dataViewWildcard": {"matchingOption": 1}}],
                    "metadata": "_Measures.State Share %",
                },
            }
        )

    if val_rules:
        visual_obj["objects"] = {"values": val_rules}

    res: dict = {
        "$schema": VISUAL_SCHEMA,
        "name": vid,
        "position": {"x": x, "y": y, "z": z, "height": h, "width": w},
        "visual": visual_obj,
    }
    if filter_config:
        res["filterConfig"] = filter_config
    return res


def _section_card(
    vid_prefix: str,
    x: int,
    y: int,
    w: int,
    h: int,
    title: str,
    icon_svg: str,
    *,
    title_w: int = 280,
) -> list[dict]:
    """Create a white rounded section card backdrop + icon + title."""
    return [
        _textbox(f"{vid_prefix}_bg", x, y, 500, w, h, "", bg="#FFFFFF", border=True, hide_header=True),
        _image(f"{vid_prefix}_ico", x + 14, y + 10, 1000, 20, 20, icon_svg, hide_header=True),
        _textbox(
            f"{vid_prefix}_title",
            x + 40,
            y + 2,
            1000,
            title_w,
            38,
            title,
            fg="#102C5B",
            size="12px",
            bold=True,
            transparent=True,
            hide_header=True,
        ),
    ]


def _filter_pill(
    vid: str,
    x: int,
    y: int,
    w: int,
    h: int,
    title: str,
    e: str,
    c: str,
    icon_svg: str,
) -> list[dict]:
    """Build a compact icon-badged Dropdown filter pill inside a white rounded card."""
    return [
        _textbox(f"{vid}_bg", x, y, 500, w, h, "", bg="#FFFFFF", border=True, hide_header=True),
        _image(f"{vid}_ico", x + 10, y + 20, 1000, 18, 18, icon_svg, hide_header=True),
        _slicer(
            vid,
            x + 32,
            y + 4,
            w - 38,
            h - 8,
            title,
            e,
            c,
            dropdown=True,
            show_header=True,
            header_size=9.0,
            z=4000,
            transparent=True,
            hide_header=True,
        ),
    ]


def _sidebar(prefix: str, active: str) -> list[dict]:
    items = [
        ("Overview", "overview", "p1_overview", "nav_overview", 124),
        ("Transactions", "transactions", "p2_txns", "nav_transactions", 174),
        ("Merchants", "merchants", "p3_merch", "nav_merchants", 224),
        ("Risk Monitor", "risk_monitor", "p4_risk", "nav_risk", 274),
        ("Database Ops", "database_ops", "p5_dbops", "nav_dbops", 324),
    ]
    out: list[dict] = [
        _textbox(f"{prefix}_sb_bg", 0, 0, 100, 212, 928, "", bg="#FFFFFF", border=True, hide_header=True),
        _image(f"{prefix}_sb_logo", 16, 12, 200, 180, 92, "finpay_logo.svg", hide_header=True),
    ]
    for label, slug, target_page, icon_base, y in items:
        is_act = label == active
        out.append(
            _textbox(
                f"{prefix}_nav_{slug}_bg",
                14,
                y,
                220,
                184,
                42,
                "",
                bg="#2878F0" if is_act else "#FFFFFF",
                border=not is_act,
                hide_header=True,
            )
        )
        out.append(
            _image(
                f"{prefix}_nav_{slug}_ico",
                24,
                y + 11,
                250,
                20,
                20,
                f"{icon_base}_active.svg" if is_act else f"{icon_base}.svg",
                hide_header=True,
            )
        )
        out.append(
            _action_button(
                f"{prefix}_nav_{slug}",
                48,
                y + 2,
                250,
                146,
                38,
                label,
                target_page=target_page,
                fg="#FFFFFF" if is_act else "#475569",
                size=11,
                bold=is_act,
                border=False,
                h_align="left",
                transparent=True,
                hide_header=True,
            )
        )
    out.append(
        _image(f"{prefix}_sb_di", 10, 710, 220, 192, 204, "digital_india_badge.svg", hide_header=True)
    )
    return out


def _header(
    prefix: str,
    title: str = "FinPay – Indian Digital Payment Monitoring & Analytics",
    subtitle: str = "Real-Time Insights. Smarter Decisions.",
    period_mode: str = "label",
) -> list[dict]:
    """Build top header banner with skyline backdrop, title, DB status, refresh, and optional period pill/slicer.

    period_mode:
      - 'label': displays Selected Period Label card (Pages 1, 2, 4; slicer lives in trend card header)
      - 'slicer': displays horizontal 7D/30D/90D slicer in top-right (Page 3)
      - 'none': omits period control and widens DB/Refreshed pills (Page 5)
    """
    title_w = 850 if period_mode == "none" else 690
    out: list[dict] = [
        _image(f"{prefix}_hdr_bg", 212, 0, 50, 1436, 82, "header_skyline_bg.svg", scaling="Fill", hide_header=True),
        _textbox(
            f"{prefix}_hdr_title",
            228,
            12,
            200,
            title_w,
            62,
            "",
            transparent=True,
            hide_header=True,
            paragraphs=[
                (title, "18px", "#102C5B", True),
                (subtitle, "11px", "#475569", False),
            ],
        ),
    ]
    if period_mode == "none":
        out.extend(
            [
                _textbox(f"{prefix}_hdr_db_bg", 1092, 18, 150, 264, 46, "", bg="#FFFFFF", border=True, hide_header=True),
                _image(f"{prefix}_hdr_db_ico", 1104, 31, 200, 20, 20, "icon_status_connected.svg", hide_header=True),
                _card(
                    f"{prefix}_hdr_db",
                    1128,
                    20,
                    222,
                    42,
                    "Database Status",
                    "DB Connection Status",
                    val_color="#16B978",
                    val_size=9.5,
                    z=200,
                    transparent=True,
                    show_title=True,
                    title_size=8.5,
                    hide_header=True,
                ),
                _textbox(f"{prefix}_hdr_ref_bg", 1368, 18, 150, 264, 46, "", bg="#FFFFFF", border=True, hide_header=True),
                _image(f"{prefix}_hdr_ref_ico", 1380, 30, 200, 22, 22, "icon_calendar.svg", hide_header=True),
                _card(
                    f"{prefix}_hdr_ref",
                    1406,
                    20,
                    220,
                    42,
                    "Last Refreshed",
                    "Last Refreshed",
                    val_color="#102C5B",
                    val_size=9.5,
                    z=200,
                    transparent=True,
                    show_title=True,
                    title_size=8.5,
                    hide_header=True,
                ),
            ]
        )
        return out

    shift = 30 if period_mode == "slicer" else 0
    out.extend(
        [
            _textbox(f"{prefix}_hdr_db_bg", 960 - shift, 18, 150, 238, 46, "", bg="#FFFFFF", border=True, hide_header=True),
            _image(f"{prefix}_hdr_db_ico", 972 - shift, 31, 200, 20, 20, "icon_status_connected.svg", hide_header=True),
            _card(
                f"{prefix}_hdr_db",
                996 - shift,
                20,
                196,
                42,
                "Database Connected",
                "DB Connection Status",
                val_color="#16B978",
                val_size=9.5,
                z=200,
                transparent=True,
                show_title=True,
                title_size=8.5,
                hide_header=True,
            ),
            _textbox(f"{prefix}_hdr_ref_bg", 1208 - shift, 18, 150, 244, 46, "", bg="#FFFFFF", border=True, hide_header=True),
            _image(f"{prefix}_hdr_ref_ico", 1220 - shift, 30, 200, 22, 22, "icon_calendar.svg", hide_header=True),
            _card(
                f"{prefix}_hdr_ref",
                1246 - shift,
                20,
                200,
                42,
                "Last Refreshed",
                "Last Refreshed",
                val_color="#102C5B",
                val_size=9.5,
                z=200,
                transparent=True,
                show_title=True,
                title_size=8.5,
                hide_header=True,
            ),
        ]
    )
    if period_mode == "label":
        out.extend(
            [
                _textbox(f"{prefix}_hdr_period_bg", 1462, 18, 150, 170, 46, "", bg="#FFFFFF", border=True, hide_header=True),
                _card(
                    f"{prefix}_hdr_period_lbl",
                    1468,
                    20,
                    158,
                    42,
                    "Active Window",
                    "Selected Period Label",
                    val_color="#102C5B",
                    val_size=11,
                    z=200,
                    transparent=True,
                    show_title=True,
                    title_size=8.5,
                    hide_header=True,
                ),
            ]
        )
    elif period_mode == "slicer":
        out.append(
            _slicer(
                f"{prefix}_hdr_period",
                1432,
                18,
                200,
                46,
                "Period",
                "india vw_period_options",
                "period_label",
                single_select=True,
                horizontal=True,
                show_header=False,
                z=4000,
                transparent=False,
                hide_header=True,
            )
        )
    return out


def _footer(prefix: str) -> list[dict]:
    return [
        _textbox(f"{prefix}_ftr_bg", 228, 872, 150, 1404, 46, "", bg="#FFFFFF", border=True, hide_header=True),
        _image(f"{prefix}_ftr_ico", 240, 885, 200, 20, 20, "ftr_shield.svg", hide_header=True),
        _textbox(
            f"{prefix}_ftr_brand",
            266,
            876,
            200,
            760,
            38,
            "FinPay  |  Real-Time Payment Analytics  •  DirectQuery (10s APR)",
            fg="#102C5B",
            size="11px",
            bold=True,
            transparent=True,
            hide_header=True,
        ),
        _image(f"{prefix}_ftr_net_ico", 1056, 885, 200, 20, 20, "ftr_settlement.svg", hide_header=True),
        _card(
            f"{prefix}_ftr_net",
            1082,
            876,
            270,
            38,
            "",
            "Net Settlement Footer",
            val_color="#102C5B",
            val_size=11,
            z=200,
            transparent=True,
            show_title=False,
            hide_header=True,
        ),
        _image(f"{prefix}_ftr_gro_ico", 1372, 885, 200, 20, 20, "ftr_growth.svg", hide_header=True),
        _card(
            f"{prefix}_ftr_gro",
            1398,
            876,
            224,
            38,
            "",
            "Growth Footer",
            val_color="#16B978",
            val_size=11,
            z=200,
            transparent=True,
            show_title=False,
            hide_header=True,
        ),
    ]


def _page_json(pid: str, display_name: str) -> dict:
    return {
        "$schema": PAGE_SCHEMA,
        "name": pid,
        "displayName": display_name,
        "displayOption": "FitToPage",
        "height": 928,
        "width": 1648,
        "objects": {
            "pageRefresh": [
                {
                    "properties": {
                        "show": _lit("true"),
                        "duration": _lit("'PT10S'"),
                    }
                }
            ]
        },
    }
