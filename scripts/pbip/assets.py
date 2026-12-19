"""Crisp, self-contained SVG asset generators for FinPay_Dashboard.Report/StaticResources/RegisteredResources."""

from __future__ import annotations

from pathlib import Path


def _svg(width: int, height: int, body: str) -> str:
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width} {height}" '
        f'width="{width}" height="{height}" fill="none">\n{body}\n</svg>\n'
    )


def _circle_badge(fill: str, inner: str, radius: int = 24) -> str:
    return _svg(
        48,
        48,
        f'  <circle cx="24" cy="24" r="{radius}" fill="{fill}"/>\n{inner}',
    )


def _rounded_badge(fill: str, inner: str, radius: int = 12) -> str:
    return _svg(
        48,
        48,
        f'  <rect x="2" y="2" width="44" height="44" rx="{radius}" fill="{fill}"/>\n{inner}',
    )


def _finpay_logo_svg() -> str:
    return _svg(
        180,
        92,
        """  <defs>
    <linearGradient id="fpSaffron" x1="28" y1="6" x2="152" y2="20" gradientUnits="userSpaceOnUse">
      <stop offset="0%" stop-color="#FF9933"/>
      <stop offset="100%" stop-color="#FFB347"/>
    </linearGradient>
    <linearGradient id="fpGreen" x1="28" y1="22" x2="152" y2="36" gradientUnits="userSpaceOnUse">
      <stop offset="0%" stop-color="#138808"/>
      <stop offset="100%" stop-color="#16B978"/>
    </linearGradient>
  </defs>
  <!-- Tricolour fluttering wave ribbon -->
  <path d="M36 16 C64 4, 108 24, 146 9 L142 18 C106 31, 64 13, 33 24 Z" fill="url(#fpSaffron)"/>
  <path d="M33 24 C64 13, 106 31, 142 18 L139 26 C105 38, 64 21, 30 31 Z" fill="#FFFFFF" stroke="#E1EAF5" stroke-width="0.6"/>
  <path d="M30 31 C64 21, 105 38, 139 26 L136 34 C104 45, 64 28, 28 38 Z" fill="url(#fpGreen)"/>
  <!-- Navy Ashoka Chakra accent -->
  <circle cx="88" cy="23.5" r="4.2" stroke="#102C5B" stroke-width="1.2" fill="none"/>
  <circle cx="88" cy="23.5" r="1.2" fill="#102C5B"/>
  <!-- FinPay wordmark -->
  <text x="90" y="67" text-anchor="middle" font-family="Segoe UI, Arial, sans-serif" font-size="31" font-weight="800" letter-spacing="-0.5" fill="#102C5B">FinPay</text>
  <text x="90" y="83" text-anchor="middle" font-family="Segoe UI, Arial, sans-serif" font-size="11" font-weight="600" letter-spacing="0.2" fill="#475569">Secure. Smart. Digital.</text>""",
    )


def _digital_india_badge_svg() -> str:
    return _svg(
        192,
        204,
        """  <defs>
    <linearGradient id="diFade" x1="96" y1="78" x2="96" y2="204" gradientUnits="userSpaceOnUse">
      <stop offset="0%" stop-color="#CFE1F6" stop-opacity="0.72"/>
      <stop offset="65%" stop-color="#DCEAF9" stop-opacity="0.52"/>
      <stop offset="100%" stop-color="#EAF2FC" stop-opacity="0.18"/>
    </linearGradient>
    <linearGradient id="diD" x1="16" y1="14" x2="54" y2="60" gradientUnits="userSpaceOnUse">
      <stop offset="0%" stop-color="#FF9933"/>
      <stop offset="55%" stop-color="#16B978"/>
      <stop offset="100%" stop-color="#2878F0"/>
    </linearGradient>
  </defs>
  <!-- Digital India emblem + title -->
  <g transform="translate(8, 8)">
    <path d="M12 10 H28 C44 10, 52 21, 52 34 C52 47, 44 58, 28 58 H12 Z" stroke="url(#diD)" stroke-width="6.5" stroke-linejoin="round" fill="none"/>
    <circle cx="25" cy="24" r="4" fill="#FF9933"/>
    <rect x="21.5" y="31" width="7" height="17" rx="3.5" fill="#138808"/>
    <path d="M36 22 C43 27, 43 41, 36 46" stroke="#2878F0" stroke-width="3" stroke-linecap="round"/>
    <text x="62" y="34" font-family="Segoe UI, Arial, sans-serif" font-size="17" font-weight="800" fill="#102C5B">Digital India</text>
    <text x="63" y="50" font-family="Segoe UI, Arial, sans-serif" font-size="10.5" font-weight="600" fill="#475569">Power To Empower</text>
  </g>
  <!-- India Gate architectural watermark -->
  <g fill="url(#diFade)">
    <rect x="34" y="84" width="124" height="8" rx="2"/>
    <rect x="44" y="92" width="104" height="10"/>
    <rect x="54" y="76" width="84" height="8" rx="2"/>
    <rect x="74" y="70" width="44" height="6" rx="2"/>
    <!-- Left & Right piers -->
    <rect x="42" y="102" width="32" height="84"/>
    <rect x="118" y="102" width="32" height="84"/>
    <!-- Top arch span -->
    <path d="M74 102 H118 V142 C118 124, 108 114, 96 114 C84 114, 74 124, 74 142 Z"/>
    <!-- Side niche accents -->
    <rect x="52" y="122" width="12" height="24" rx="6" fill="#F3F7FD" fill-opacity="0.7"/>
    <rect x="128" y="122" width="12" height="24" rx="6" fill="#F3F7FD" fill-opacity="0.7"/>
    <!-- Plinth steps -->
    <rect x="24" y="186" width="144" height="7" rx="2"/>
    <rect x="14" y="193" width="164" height="8" rx="2"/>
  </g>""",
    )


def _header_skyline_bg_svg() -> str:
    return _svg(
        1436,
        82,
        """  <defs>
    <linearGradient id="hdrGrad" x1="0" y1="0" x2="1436" y2="82" gradientUnits="userSpaceOnUse">
      <stop offset="0%" stop-color="#E6F0FC"/>
      <stop offset="50%" stop-color="#EDF4FD"/>
      <stop offset="100%" stop-color="#F3F7FD"/>
    </linearGradient>
    <linearGradient id="skyFade" x1="718" y1="22" x2="718" y2="82" gradientUnits="userSpaceOnUse">
      <stop offset="0%" stop-color="#C5DAF4" stop-opacity="0.45"/>
      <stop offset="100%" stop-color="#DAE8F9" stop-opacity="0.16"/>
    </linearGradient>
  </defs>
  <rect x="0" y="0" width="1436" height="82" fill="url(#hdrGrad)"/>
  <!-- Translucent Indian skyline & monuments silhouette -->
  <path d="M0 82 V66 H38 V52 H62 V64 H92 V42 H116 V64 H158 V56 H196 V66 H244 V44 H268 V36 H290 V44 H316 V66 H368 V54 H404 V66 H452 V48 H466 V40 H488 V40 H502 V48 H518 V66 H564 V58 H618 V44 C618 32, 636 24, 646 24 C656 24, 674 32, 674 44 V66 H712 V54 H752 V38 H774 V26 H796 V38 H818 V66 H856 V48 H892 V66 H932 V40 H966 V66 H1014 V50 H1048 V66 H1094 V34 H1118 V24 H1140 V34 H1164 V66 H1214 V52 H1258 V66 H1302 V42 H1336 V66 H1382 V50 H1414 V66 H1436 V82 Z" fill="url(#skyFade)"/>
  <!-- India Gate arch detail near center -->
  <path d="M776 66 V54 C776 47, 786 47, 786 54 V66 Z" fill="#EDF4FD" fill-opacity="0.65"/>""",
    )


def _upi_phone_graphic_svg() -> str:
    return _svg(
        152,
        232,
        """  <defs>
    <linearGradient id="phoneBody" x1="26" y1="16" x2="128" y2="210" gradientUnits="userSpaceOnUse">
      <stop offset="0%" stop-color="#1E3A6E"/>
      <stop offset="100%" stop-color="#102C5B"/>
    </linearGradient>
    <linearGradient id="phoneScreen" x1="34" y1="28" x2="118" y2="196" gradientUnits="userSpaceOnUse">
      <stop offset="0%" stop-color="#FFFFFF"/>
      <stop offset="100%" stop-color="#EDF4FD"/>
    </linearGradient>
  </defs>
  <ellipse cx="78" cy="218" rx="46" ry="8" fill="#C7D9F0" fill-opacity="0.55"/>
  <g transform="rotate(-6 76 112)">
    <rect x="24" y="14" width="104" height="196" rx="18" fill="url(#phoneBody)" stroke="#3B5B94" stroke-width="1.5"/>
    <rect x="31" y="23" width="90" height="178" rx="12" fill="url(#phoneScreen)"/>
    <!-- Speaker notch -->
    <rect x="61" y="28" width="30" height="4" rx="2" fill="#CBD5E1"/>
    <!-- UPI badge -->
    <rect x="41" y="42" width="70" height="26" rx="7" fill="#F3F7FD" stroke="#E1EAF5" stroke-width="1"/>
    <text x="65" y="60" text-anchor="middle" font-family="Segoe UI, Arial, sans-serif" font-size="14" font-weight="800" fill="#102C5B">UPI</text>
    <polygon points="86,49 95,55 86,61" fill="#FF9933"/>
    <polygon points="93,49 102,55 93,61" fill="#138808"/>
    <!-- Success ring & checkmark -->
    <circle cx="76" cy="108" r="26" fill="#E8F8F1"/>
    <circle cx="76" cy="108" r="20" fill="#16B978"/>
    <path d="M67 108.5 L73.5 115 L86 101" stroke="#FFFFFF" stroke-width="3.4" stroke-linecap="round" stroke-linejoin="round"/>
    <!-- Status text -->
    <text x="76" y="152" text-anchor="middle" font-family="Segoe UI, Arial, sans-serif" font-size="11.5" font-weight="700" fill="#102C5B">Payment</text>
    <text x="76" y="166" text-anchor="middle" font-family="Segoe UI, Arial, sans-serif" font-size="11.5" font-weight="700" fill="#102C5B">Successful!</text>
    <rect x="46" y="177" width="60" height="13" rx="6.5" fill="#EAF2FE"/>
    <text x="76" y="186.5" text-anchor="middle" font-family="Segoe UI, Arial, sans-serif" font-size="7.2" font-weight="600" fill="#2878F0">Digital India</text>
  </g>""",
    )


def _nav_icon(kind: str, active: bool) -> str:
    stroke = "#FFFFFF" if active else "#6B7A90"
    if kind == "overview":
        body = (
            f'  <path d="M3 9.5 L10 3.5 L17 9.5 V16.5 C17 17.1 16.5 17.5 16 17.5 H12.5 V12.5 H7.5 V17.5 H4 C3.5 17.5 3 17.1 3 16.5 Z" '
            f'stroke="{stroke}" stroke-width="1.8" stroke-linejoin="round"/>'
        )
    elif kind == "transactions":
        body = (
            f'  <rect x="3" y="4" width="14" height="12" rx="2" stroke="{stroke}" stroke-width="1.8"/>\n'
            f'  <path d="M3 8.5 H17 M6.5 12 H10.5 M12.5 12 H14" stroke="{stroke}" stroke-width="1.7" stroke-linecap="round"/>'
        )
    elif kind == "merchants":
        body = (
            f'  <path d="M3.5 8 L5 4 H15 L16.5 8 C16.5 9.4 15.4 10.2 14.3 10.2 C13.2 10.2 12.2 9.4 12.2 8 '
            f'C12.2 9.4 11.1 10.2 10 10.2 C8.9 10.2 7.8 9.4 7.8 8 C7.8 9.4 6.8 10.2 5.7 10.2 C4.6 10.2 3.5 9.4 3.5 8 Z" '
            f'stroke="{stroke}" stroke-width="1.6" stroke-linejoin="round"/>\n'
            f'  <path d="M4.5 10.2 V16.5 H15.5 V10.2 M8.5 16.5 V12.5 H11.5 V16.5" stroke="{stroke}" stroke-width="1.6" stroke-linejoin="round"/>'
        )
    elif kind == "risk":
        body = (
            f'  <path d="M10 2.5 L16 5 V9.8 C16 13.8 13.4 16.4 10 17.8 C6.6 16.4 4 13.8 4 9.8 V5 Z" '
            f'stroke="{stroke}" stroke-width="1.7" stroke-linejoin="round"/>\n'
            f'  <path d="M7.4 10.2 L9.3 12.1 L13 8.2" stroke="{stroke}" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"/>'
        )
    else:  # dbops
        body = (
            f'  <ellipse cx="10" cy="5.5" rx="6" ry="2.5" stroke="{stroke}" stroke-width="1.7"/>\n'
            f'  <path d="M4 5.5 V14.5 C4 15.9 6.7 17 10 17 C13.3 17 16 15.9 16 14.5 V5.5" stroke="{stroke}" stroke-width="1.7"/>\n'
            f'  <path d="M4 10 C4 11.4 6.7 12.5 10 12.5 C13.3 12.5 16 11.4 16 10" stroke="{stroke}" stroke-width="1.6"/>'
        )
    return _svg(20, 20, body)


def _build_svg_assets() -> dict[str, str]:
    assets: dict[str, str] = {
        # Hero / Brand / Layout SVGs
        "finpay_logo.svg": _finpay_logo_svg(),
        "digital_india_badge.svg": _digital_india_badge_svg(),
        "header_skyline_bg.svg": _header_skyline_bg_svg(),
        "upi_phone_graphic.svg": _upi_phone_graphic_svg(),
        # Navigation icons (inactive & active)
        "nav_overview.svg": _nav_icon("overview", False),
        "nav_overview_active.svg": _nav_icon("overview", True),
        "nav_transactions.svg": _nav_icon("transactions", False),
        "nav_transactions_active.svg": _nav_icon("transactions", True),
        "nav_merchants.svg": _nav_icon("merchants", False),
        "nav_merchants_active.svg": _nav_icon("merchants", True),
        "nav_risk.svg": _nav_icon("risk", False),
        "nav_risk_active.svg": _nav_icon("risk", True),
        "nav_dbops.svg": _nav_icon("dbops", False),
        "nav_dbops_active.svg": _nav_icon("dbops", True),
        # Header icons
        "icon_status_connected.svg": _svg(
            20,
            20,
            '  <circle cx="10" cy="10" r="8.5" fill="#E8F8F1"/>\n  <circle cx="10" cy="10" r="5.5" fill="#16B978"/>',
        ),
        "icon_calendar.svg": _svg(
            22,
            22,
            '  <rect x="2.5" y="4" width="17" height="15" rx="3" fill="#EAF2FE" stroke="#2878F0" stroke-width="1.6"/>\n'
            '  <path d="M2.5 9 H19.5 M7 2.2 V5.5 M15 2.2 V5.5" stroke="#2878F0" stroke-width="1.7" stroke-linecap="round"/>\n'
            '  <circle cx="7.5" cy="13" r="1.2" fill="#2878F0"/><circle cx="11" cy="13" r="1.2" fill="#2878F0"/><circle cx="14.5" cy="13" r="1.2" fill="#2878F0"/>',
        ),
        # KPI icon badges (48x48)
        "kpi_txns.svg": _circle_badge(
            "#2878F0",
            '  <rect x="13" y="16" width="22" height="16" rx="3" stroke="#FFFFFF" stroke-width="2.2"/>\n'
            '  <path d="M13 21.5 H35 M17.5 27 H23.5" stroke="#FFFFFF" stroke-width="2.2" stroke-linecap="round"/>',
        ),
        "kpi_txns_swap.svg": _circle_badge(
            "#2878F0",
            '  <path d="M15 20 H32 M28 16 L33 20 L28 24 M33 28 H16 M20 24 L15 28 L20 32" stroke="#FFFFFF" stroke-width="2.3" stroke-linecap="round" stroke-linejoin="round"/>',
        ),
        "kpi_volume_inr.svg": _circle_badge(
            "#16B978",
            '  <path d="M18 16 H30 M18 21.5 H30 M18 16 C23 16 26 18 26 21.5 C26 25 22.5 27 18 27 L28.5 34" stroke="#FFFFFF" stroke-width="2.4" stroke-linecap="round" stroke-linejoin="round"/>',
        ),
        "kpi_approval.svg": _circle_badge(
            "#7C5DFA",
            '  <path d="M16 24.5 L21.5 30 L32.5 18.5" stroke="#FFFFFF" stroke-width="2.8" stroke-linecap="round" stroke-linejoin="round"/>',
        ),
        "kpi_failed.svg": _circle_badge(
            "#EA4561",
            '  <path d="M24 15 V26" stroke="#FFFFFF" stroke-width="3" stroke-linecap="round"/>\n'
            '  <circle cx="24" cy="32" r="2" fill="#FFFFFF"/>',
        ),
        "kpi_failed_tri.svg": _svg(
            48,
            48,
            '  <path d="M21.4 8.5 C22.5 6.5 25.5 6.5 26.6 8.5 L41.5 35.5 C42.6 37.5 41.2 40 38.9 40 H9.1 C6.8 40 5.4 37.5 6.5 35.5 Z" fill="#EA4561"/>\n'
            '  <path d="M24 17.5 V27" stroke="#FFFFFF" stroke-width="2.8" stroke-linecap="round"/>\n'
            '  <circle cx="24" cy="33" r="1.9" fill="#FFFFFF"/>',
        ),
        "kpi_pending_clock.svg": _circle_badge(
            "#F5A623",
            '  <circle cx="24" cy="24" r="11" stroke="#FFFFFF" stroke-width="2.3"/>\n'
            '  <path d="M24 18 V24.5 L28.5 27.5" stroke="#FFFFFF" stroke-width="2.4" stroke-linecap="round" stroke-linejoin="round"/>',
        ),
        "kpi_risk_shield.svg": _circle_badge(
            "#16B978",
            '  <path d="M24 13 L33 16.8 V23.5 C33 29.2 29.2 33 24 35.2 C18.8 33 15 29.2 15 23.5 V16.8 Z" fill="#FFFFFF" fill-opacity="0.18" stroke="#FFFFFF" stroke-width="2.2" stroke-linejoin="round"/>\n'
            '  <path d="M19.8 24.3 L22.8 27.3 L28.5 21.2" stroke="#FFFFFF" stroke-width="2.4" stroke-linecap="round" stroke-linejoin="round"/>',
        ),
        "kpi_fraud_lock.svg": _rounded_badge(
            "#2878F0",
            '  <rect x="16" y="22" width="16" height="12" rx="2.5" fill="#FFFFFF"/>\n'
            '  <path d="M19.5 22 V18.5 C19.5 16 21.5 14 24 14 C26.5 14 28.5 16 28.5 18.5 V22" stroke="#FFFFFF" stroke-width="2.4" stroke-linecap="round"/>\n'
            '  <circle cx="24" cy="28" r="1.8" fill="#2878F0"/>',
        ),
        "kpi_merchant.svg": _rounded_badge(
            "#2878F0",
            '  <path d="M13 20 L15.5 14.5 H32.5 L35 20 C35 22 33.4 23.4 31.6 23.4 C29.8 23.4 28.3 22 28.3 20 C28.3 22 26.5 23.4 24 23.4 C21.5 23.4 19.7 22 19.7 20 C19.7 22 18.2 23.4 16.4 23.4 C14.6 23.4 13 22 13 20 Z" stroke="#FFFFFF" stroke-width="2.1" stroke-linejoin="round"/>\n'
            '  <path d="M15.5 23.4 V33.5 H32.5 V23.4 M21.5 33.5 V27 H26.5 V33.5" stroke="#FFFFFF" stroke-width="2.1" stroke-linejoin="round"/>',
        ),
        "kpi_region.svg": _circle_badge(
            "#2878F0",
            '  <path d="M24 13 C19.3 13 15.5 16.8 15.5 21.5 C15.5 27.6 24 35.5 24 35.5 C24 35.5 32.5 27.6 32.5 21.5 C32.5 16.8 28.7 13 24 13 Z" fill="#FFFFFF"/>\n'
            '  <circle cx="24" cy="21.5" r="3.4" fill="#2878F0"/>',
        ),
        "kpi_handshake.svg": _circle_badge(
            "#2878F0",
            '  <path d="M13 24 L18.5 18.5 L23 22 L29.5 17.5 L35 23 M18 28 L22 31.5 C23.5 32.8 25.5 32.5 27 31 L33 25" stroke="#FFFFFF" stroke-width="2.3" stroke-linecap="round" stroke-linejoin="round"/>',
        ),
        "kpi_cart.svg": _circle_badge(
            "#2878F0",
            '  <path d="M13.5 16.5 H17 L19.8 28.5 H31.5 L34.5 19.5 H18.5" stroke="#FFFFFF" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round"/>\n'
            '  <circle cx="21" cy="33" r="2" fill="#FFFFFF"/><circle cx="30" cy="33" r="2" fill="#FFFFFF"/>',
        ),
        "kpi_sql_ref.svg": _circle_badge(
            "#2878F0",
            '  <path d="M20 15 L17.5 33 M28.5 15 L26 33 M15 21 H32.5 M14 27.5 H31.5" stroke="#FFFFFF" stroke-width="2.4" stroke-linecap="round"/>',
        ),
        "kpi_sql_op.svg": _circle_badge(
            "#102C5B",
            '  <rect x="13.5" y="15.5" width="21" height="17" rx="3" stroke="#FFFFFF" stroke-width="2.1"/>\n'
            '  <path d="M17.5 21.5 L21 24.5 L17.5 27.5 M23.5 27.5 H29" stroke="#FFFFFF" stroke-width="2.1" stroke-linecap="round" stroke-linejoin="round"/>',
        ),
        "kpi_sql_insert.svg": _circle_badge(
            "#16B978",
            '  <path d="M24 15.5 V32.5 M15.5 24 H32.5" stroke="#FFFFFF" stroke-width="3" stroke-linecap="round"/>',
        ),
        "kpi_sql_update.svg": _circle_badge(
            "#F5A623",
            '  <path d="M32 21 A9 9 0 0 0 16.5 18.5 M16 27 A9 9 0 0 0 31.5 29.5" stroke="#FFFFFF" stroke-width="2.4" stroke-linecap="round"/>\n'
            '  <path d="M28.5 17 L32.5 21.2 L27.5 22.5 M19.5 31 L15.5 26.8 L20.5 25.5" stroke="#FFFFFF" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round"/>',
        ),
        "kpi_sql_delete.svg": _circle_badge(
            "#EA4561",
            '  <path d="M16.5 19 H31.5 M20.5 19 V16 H27.5 V19 M18.5 19 L19.5 32.5 H28.5 L29.5 19 M22.5 22.5 V29 M25.5 22.5 V29" stroke="#FFFFFF" stroke-width="2.1" stroke-linecap="round" stroke-linejoin="round"/>',
        ),
        # Section header icons (20x20)
        "sec_trend.svg": _svg(
            20,
            20,
            '  <path d="M3 16.5 H17 M5 14 V10 M9.5 14 V7 M14 14 V4.5" stroke="#2878F0" stroke-width="2.2" stroke-linecap="round"/>\n'
            '  <path d="M4.5 7.5 L9.5 4.5 L14.5 3" stroke="#31B9E8" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"/>',
        ),
        "sec_donut.svg": _svg(
            20,
            20,
            '  <circle cx="10" cy="10" r="7" stroke="#2878F0" stroke-width="3.2"/>\n'
            '  <path d="M10 3 A7 7 0 0 1 17 10" stroke="#16B978" stroke-width="3.2" stroke-linecap="round"/>',
        ),
        "sec_map_pin.svg": _svg(
            20,
            20,
            '  <path d="M10 2.5 C6.8 2.5 4.2 5 4.2 8.2 C4.2 12.6 10 17.8 10 17.8 C10 17.8 15.8 12.6 15.8 8.2 C15.8 5 13.2 2.5 10 2.5 Z" fill="#2878F0"/>\n'
            '  <circle cx="10" cy="8.2" r="2.3" fill="#FFFFFF"/>',
        ),
        "sec_bolt.svg": _svg(
            20,
            20,
            '  <path d="M11 2.2 L4.5 11 H9.8 L8.8 17.8 L15.5 9 H10.2 Z" fill="#2878F0" stroke="#2878F0" stroke-width="1" stroke-linejoin="round"/>',
        ),
        "sec_lightbulb.svg": _svg(
            20,
            20,
            '  <path d="M10 3 C7 3 4.8 5.2 4.8 8 C4.8 9.9 5.9 11.4 7.3 12.4 V14.2 H12.7 V12.4 C14.1 11.4 15.2 9.9 15.2 8 C15.2 5.2 13 3 10 3 Z" fill="#F5A623"/>\n'
            '  <path d="M7.8 16 H12.2 M8.5 18 H11.5" stroke="#D97706" stroke-width="1.6" stroke-linecap="round"/>',
        ),
        "sec_trophy.svg": _svg(
            20,
            20,
            '  <path d="M6 3.5 H14 V8.5 C14 10.8 12.2 12.6 10 12.6 C7.8 12.6 6 10.8 6 8.5 Z" fill="#F5A623"/>\n'
            '  <path d="M6 5 H3.8 C3.8 7.5 4.8 8.8 6 9 M14 5 H16.2 C16.2 7.5 15.2 8.8 14 9 M10 12.6 V15.8 M7.2 16.5 H12.8" stroke="#D97706" stroke-width="1.6" stroke-linecap="round"/>',
        ),
        "sec_shield_blue.svg": _svg(
            20,
            20,
            '  <path d="M10 2.5 L16.2 5.2 V9.8 C16.2 13.8 13.5 16.5 10 18 C6.5 16.5 3.8 13.8 3.8 9.8 V5.2 Z" fill="#2878F0"/>\n'
            '  <path d="M7.4 10.2 L9.3 12.1 L12.9 8.3" stroke="#FFFFFF" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"/>',
        ),
        "sec_db_table.svg": _svg(
            20,
            20,
            '  <rect x="3" y="3.5" width="14" height="13" rx="2" stroke="#102C5B" stroke-width="1.7"/>\n'
            '  <path d="M3 8 H17 M8 8 V16.5 M12.5 8 V16.5 M3 12.2 H17" stroke="#102C5B" stroke-width="1.4"/>',
        ),
        # Filter strip icons (18x18)
        "flt_method.svg": _svg(
            18,
            18,
            '  <rect x="2" y="3.5" width="14" height="11" rx="2.2" fill="#EAF2FE" stroke="#2878F0" stroke-width="1.5"/>\n'
            '  <path d="M2 7.2 H16 M5 10.8 H8.5" stroke="#2878F0" stroke-width="1.5" stroke-linecap="round"/>',
        ),
        "flt_merchant.svg": _svg(
            18,
            18,
            '  <path d="M2.5 7 L4 3.5 H14 L15.5 7 C15.5 8.3 14.5 9 13.5 9 C12.5 9 11.6 8.3 11.6 7 C11.6 8.3 10.5 9 9 9 C7.5 9 6.4 8.3 6.4 7 C6.4 8.3 5.5 9 4.5 9 C3.5 9 2.5 8.3 2.5 7 Z" fill="#EAF2FE" stroke="#2878F0" stroke-width="1.4" stroke-linejoin="round"/>\n'
            '  <path d="M3.8 9 V14.8 H14.2 V9" stroke="#2878F0" stroke-width="1.4"/>',
        ),
        "flt_gateway.svg": _svg(
            18,
            18,
            '  <circle cx="4.5" cy="4.5" r="2" fill="#2878F0"/><circle cx="13.5" cy="4.5" r="2" fill="#2878F0"/>\n'
            '  <circle cx="9" cy="9" r="2.2" fill="#31B9E8"/><circle cx="4.5" cy="13.5" r="2" fill="#2878F0"/><circle cx="13.5" cy="13.5" r="2" fill="#2878F0"/>\n'
            '  <path d="M6 6 L7.5 7.5 M12 6 L10.5 7.5 M6 12 L7.5 10.5 M12 12 L10.5 10.5" stroke="#2878F0" stroke-width="1.4" stroke-linecap="round"/>',
        ),
        "flt_check.svg": _svg(
            18,
            18,
            '  <circle cx="9" cy="9" r="7" fill="#16B978"/>\n'
            '  <path d="M5.8 9.2 L8 11.4 L12.4 6.8" stroke="#FFFFFF" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"/>',
        ),
        # Key Insights row badges (34x34)
        "ins_trend_green.svg": _svg(
            34,
            34,
            '  <circle cx="17" cy="17" r="16" fill="#E8F8F1"/>\n'
            '  <path d="M10 21 L14.5 16.5 L18 19 L24 13 M20 13 H24 V17" stroke="#16B978" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round"/>',
        ),
        "ins_upi_blue.svg": _svg(
            34,
            34,
            '  <circle cx="17" cy="17" r="16" fill="#EAF2FE"/>\n'
            '  <path d="M11 23 V16 M17 23 V12 M23 23 V14" stroke="#2878F0" stroke-width="2.6" stroke-linecap="round"/>',
        ),
        "ins_warn_amber.svg": _svg(
            34,
            34,
            '  <circle cx="17" cy="17" r="16" fill="#FEF3C7"/>\n'
            '  <path d="M17 9.5 L25 23.5 H9 Z" fill="#F5A623"/>\n'
            '  <path d="M17 14.5 V18.5" stroke="#FFFFFF" stroke-width="2" stroke-linecap="round"/>\n'
            '  <circle cx="17" cy="21" r="1.1" fill="#FFFFFF"/>',
        ),
        "ins_trophy_purple.svg": _svg(
            34,
            34,
            '  <circle cx="17" cy="17" r="16" fill="#F1EDFF"/>\n'
            '  <path d="M12.5 11 H21.5 V16 C21.5 18.5 19.5 20.5 17 20.5 C14.5 20.5 12.5 18.5 12.5 16 Z" fill="#7C5DFA"/>\n'
            '  <path d="M17 20.5 V23.5 M13.8 24 H20.2" stroke="#7C5DFA" stroke-width="2" stroke-linecap="round"/>',
        ),
        "ins_pin_red.svg": _svg(
            34,
            34,
            '  <circle cx="17" cy="17" r="16" fill="#FEE2E2"/>\n'
            '  <path d="M17 9.5 C13.8 9.5 11.2 12 11.2 15.2 C11.2 19.4 17 24.8 17 24.8 C17 24.8 22.8 19.4 22.8 15.2 C22.8 12 20.2 9.5 17 9.5 Z" fill="#EA4561"/>\n'
            '  <circle cx="17" cy="15.2" r="2.2" fill="#FFFFFF"/>',
        ),
        "ins_shield_green.svg": _svg(
            34,
            34,
            '  <circle cx="17" cy="17" r="16" fill="#E8F8F1"/>\n'
            '  <path d="M17 9.5 L23.5 12.2 V16.8 C23.5 20.8 20.6 23.5 17 25 C13.4 23.5 10.5 20.8 10.5 16.8 V12.2 Z" fill="#16B978"/>\n'
            '  <path d="M14.2 17.2 L16.2 19.2 L20 15.2" stroke="#FFFFFF" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/>',
        ),
        # Footer icons (20x20)
        "ftr_shield.svg": _svg(
            20,
            20,
            '  <path d="M10 2.5 L16 5 V9.5 C16 13.5 13.4 16.2 10 17.7 C6.6 16.2 4 13.5 4 9.5 V5 Z" fill="#102C5B"/>\n'
            '  <path d="M7.5 10 L9.4 11.9 L12.8 8.3" stroke="#FFFFFF" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round"/>',
        ),
        "ftr_settlement.svg": _svg(
            20,
            20,
            '  <ellipse cx="10" cy="6" rx="5.5" ry="2.2" fill="#F5A623"/>\n'
            '  <path d="M4.5 6 V14 C4.5 15.2 7 16.2 10 16.2 C13 16.2 15.5 15.2 15.5 14 V6" fill="#102C5B" fill-opacity="0.88"/>\n'
            '  <path d="M4.5 10 C4.5 11.2 7 12.2 10 12.2 C13 12.2 15.5 11.2 15.5 10" stroke="#F5A623" stroke-width="1.4"/>',
        ),
        "ftr_growth.svg": _svg(
            20,
            20,
            '  <path d="M3 14.5 L8 9.5 L11.5 12.5 L17 6.5 M13 6.5 H17 V10.5" stroke="#16B978" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round"/>',
        ),
    }
    return assets


SVG_ASSETS: dict[str, str] = _build_svg_assets()


def write_svg_assets(reg_dir: Path) -> list[str]:
    """Write all SVG assets to RegisteredResources and remove stale SVGs."""
    reg_dir.mkdir(parents=True, exist_ok=True)
    expected = set(SVG_ASSETS.keys())
    for stale in reg_dir.glob("*.svg"):
        if stale.name not in expected:
            stale.unlink()
    for fname, content in SVG_ASSETS.items():
        (reg_dir / fname).write_text(content.replace("\r\n", "\n"), encoding="utf-8", newline="\n")
    return sorted(SVG_ASSETS.keys())
