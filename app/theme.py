"""산림지킴이 디자인 시스템: 색상 토큰, 아이콘, 배경 사진, 전역 CSS."""

from __future__ import annotations

import base64
from functools import lru_cache
from pathlib import Path

ASSETS_DIR = Path(__file__).resolve().parent / "assets"

# ---------------------------------------------------------------------------
# 아이콘 (currentColor 기반 인라인 SVG)
# ---------------------------------------------------------------------------
ICONS: dict[str, str] = {
    "mountain": '<svg viewBox="0 0 24 24" fill="currentColor"><path d="M1.5 20 8.5 8l3.6 6.1L15 10l7.5 10z"/></svg>',
    "leaf": (
        '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" '
        'stroke-linecap="round" stroke-linejoin="round"><path d="M11 20A7 7 0 0 1 9.8 6.1C15.5 5 17 4.48 '
        '19 2c1 2 2 4.18 2 8 0 5.5-4.78 10-10 10Z"/><path d="M2 21c0-3 1.85-5.36 5.08-6C9.5 14.52 12 13 13 12"/></svg>'
    ),
    "paw": (
        '<svg viewBox="0 0 24 24" fill="currentColor"><circle cx="5.5" cy="10" r="2.3"/><circle cx="9.5" cy="5.5" r="2.3"/>'
        '<circle cx="14.5" cy="5.5" r="2.3"/><circle cx="18.5" cy="10" r="2.3"/>'
        '<path d="M12 11c-2.6 0-6 4.3-6 7.1 0 1.7 1.3 2.6 2.9 2.6 1.3 0 2-.6 3.1-.6s1.8.6 3.1.6c1.6 0 2.9-.9 2.9-2.6 0-2.8-3.4-7.1-6-7.1z"/></svg>'
    ),
    "trees": (
        '<svg viewBox="0 0 24 24" fill="currentColor"><path d="M8 2 3.2 9.5h2.6L2.6 14.6h4.4V21h2v-6.4h4.4L10.2 9.5h2.6z"/>'
        '<path d="M17 5.5l-3.6 5.6h2l-2.6 4.1h3.2V21h2v-5.8h3.2l-2.6-4.1h2z"/></svg>'
    ),
    "bars": (
        '<svg viewBox="0 0 24 24" fill="currentColor"><rect x="3" y="12" width="4.2" height="9" rx="1"/>'
        '<rect x="9.9" y="6" width="4.2" height="15" rx="1"/><rect x="16.8" y="3" width="4.2" height="18" rx="1"/></svg>'
    ),
    "pie": (
        '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2"><path d="M21.2 15.9A10 10 0 1 1 8 2.8"/>'
        '<path d="M22 12A10 10 0 0 0 12 2v10z" fill="currentColor"/></svg>'
    ),
    "shield": (
        '<svg viewBox="0 0 24 24" fill="currentColor"><path d="M12 1.8 3.8 5v6.2c0 5.4 3.5 10.1 8.2 11 4.7-.9 8.2-5.6 8.2-11V5z"/>'
        '<path d="M12 6.5 9 11h1.6l-2 3h2.6v2.5h1.6V14h2.6l-2-3H15z" fill="#fff"/></svg>'
    ),
    "trend": (
        '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.4" stroke-linecap="round" '
        'stroke-linejoin="round"><path d="M3 17l6-6 4 4 8-8"/><path d="M15 7h6v6"/></svg>'
    ),
    "pin": (
        '<svg viewBox="0 0 24 24" fill="currentColor"><path d="M12 2a7 7 0 0 0-7 7c0 5 7 13 7 13s7-8 7-13a7 7 0 0 0-7-7zm0 '
        '9.5A2.5 2.5 0 1 1 12 6.5a2.5 2.5 0 0 1 0 5z"/></svg>'
    ),
    "bulb": (
        '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" '
        'stroke-linejoin="round"><path d="M9 18h6M10 22h4"/><path d="M12 2a7 7 0 0 0-4 12.7V17h8v-2.3A7 7 0 0 0 12 2z"/></svg>'
    ),
    "calendar": (
        '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round">'
        '<rect x="3" y="4.5" width="18" height="16.5" rx="2"/><path d="M3 9.5h18M8 2.5v4M16 2.5v4"/>'
        '<path d="M7.5 13.5h2M11 13.5h2M14.5 13.5h2M7.5 17h2M11 17h2" stroke-width="2.2"/></svg>'
    ),
    "tree": '<svg viewBox="0 0 24 24" fill="currentColor"><path d="M12 1.5 6 10h3l-4 6h6v6.5h2V16h6l-4-6h3z"/></svg>',
    "home": '<svg viewBox="0 0 24 24" fill="currentColor"><path d="M12 2.5 1.5 11.5H4.5V21.5h6v-6h3v6h6v-10h3z"/></svg>',
    "doc": (
        '<svg viewBox="0 0 24 24" fill="currentColor"><path d="M5 2h9.5L20 7.5V21a1 1 0 0 1-1 1H5a1 1 0 0 1-1-1V3a1 1 0 0 1 1-1z"/>'
        '<path d="M8 12h8M8 15.5h8M8 19h5" stroke="#145C3B" stroke-width="1.8"/></svg>'
    ),
    "search": (
        '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.4" stroke-linecap="round">'
        '<circle cx="11" cy="11" r="7"/><path d="m20 20-4-4"/></svg>'
    ),
    "check": (
        '<svg viewBox="0 0 24 24"><circle cx="12" cy="12" r="11" fill="#238253"/>'
        '<path d="m7 12.5 3.2 3.2L17 9" fill="none" stroke="#fff" stroke-width="2.6" stroke-linecap="round" '
        'stroke-linejoin="round"/></svg>'
    ),
    "database": (
        '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2"><ellipse cx="12" cy="5" rx="8" ry="3"/>'
        '<path d="M4 5v14c0 1.7 3.6 3 8 3s8-1.3 8-3V5"/><path d="M4 12c0 1.7 3.6 3 8 3s8-1.3 8-3"/></svg>'
    ),
}

# 사이드바 메뉴 (표시명, Material 아이콘)
NAV_ITEMS: list[tuple[str, str]] = [
    ("대시보드", ":material/home:"),
    ("국립공원 생물자원", ":material/pets:"),
    ("산림보호구역", ":material/shield:"),
    ("공간 진단", ":material/location_on:"),
    ("데이터 출처", ":material/description:"),
]


def icon(name: str, cls: str = "") -> str:
    """아이콘 SVG를 span으로 감싸 반환한다."""
    return f'<span class="ico {cls}">{ICONS[name]}</span>'


# ---------------------------------------------------------------------------
# 배경 사진 (app/assets) — 인터넷 없이도 보이도록 CSS에 직접 넣는다.
# ---------------------------------------------------------------------------
@lru_cache(maxsize=None)
def _photo_uri(file_name: str) -> str:
    path = ASSETS_DIR / file_name
    if not path.exists():
        return ""  # 사진이 없으면 아래 CSS의 단색 배경만 쓰인다.
    return "data:image/jpeg;base64," + base64.b64encode(path.read_bytes()).decode("ascii")


def logo_svg() -> str:
    return (
        '<svg class="brand-logo" viewBox="0 0 120 52" xmlns="http://www.w3.org/2000/svg">'
        '<path d="M2 50 38 10 58 32 74 16 118 50z" fill="#6EBB91"/>'
        '<path d="M38 10 30 19 38 16 44 22 47 20z" fill="#EAF7EE"/>'
        '<path d="M74 16 68 23 74 21 79 25z" fill="#EAF7EE"/>'
        '<path d="M2 50 38 10 30 50z" fill="#238253" opacity="0.55"/></svg>'
    )


# ---------------------------------------------------------------------------
# 전역 CSS
# ---------------------------------------------------------------------------
def global_css() -> str:
    return (
        _CSS.replace("__SIDEBAR_PHOTO__", _photo_uri("sidebar_forest.jpg"))
        .replace("__HEADER_PHOTO__", _photo_uri("header_forest.jpg"))
    )


_CSS = """
<style>
@import url('https://cdn.jsdelivr.net/gh/orioncactus/pretendard@v1.3.9/dist/web/variable/pretendardvariable-dynamic-subset.min.css');

:root {
  --primary:#145C3B; --secondary:#238253; --accent:#6EBB91; --bg:#F3F7F3; --card:#FFFFFF;
  --text:#18392B; --sub:#718477; --line:#DFE9E1; --tint:#EBF4EE;
  --radius:10px; --shadow:0 1px 3px rgba(24,57,43,0.06);
}
html, body, .stApp, .stApp p, .stApp button, .stApp input, .stApp textarea, .stApp label {
  font-family:'Pretendard Variable', Pretendard, 'Noto Sans KR', sans-serif;
}
.stApp { background:var(--bg); color:var(--text); }
[data-testid="stHeader"] { background:transparent; height:2.5rem; }
[data-testid="stAppDeployButton"] { display:none; }
[data-testid="stIconMaterial"] { font-family:'Material Symbols Rounded' !important; }
.block-container { padding:1.1rem 1.75rem 3rem; max-width:1680px; }
[data-testid="stMainBlockContainer"] > div > [data-testid="stVerticalBlock"] { gap:0.9rem; }
h1, h2, h3, h4 { font-family:inherit !important; color:var(--text); }
.ico { display:inline-flex; width:18px; height:18px; flex-shrink:0; }
.ico svg { width:100%; height:100%; }

/* ---------------- 사이드바 ---------------- */
section[data-testid="stSidebar"][aria-expanded="true"] { width:236px !important; min-width:236px !important; }
section[data-testid="stSidebar"] > div:first-child {
  background:url("__SIDEBAR_PHOTO__") center bottom / cover no-repeat, #0A4A2C;
}
section[data-testid="stSidebar"] [data-testid="stSidebarHeader"] { padding-bottom:0; }
section[data-testid="stSidebar"] [data-testid="stSidebarHeader"] button,
section[data-testid="stSidebar"] [data-testid="stSidebarHeader"] [data-testid="stIconMaterial"] { color:#fff !important; }
section[data-testid="stSidebar"] [data-testid="stSidebarUserContent"] { padding:0 12px 200px; }
.brand { padding:0 8px 18px; border-bottom:1px solid rgba(255,255,255,0.14); margin-bottom:6px; }
.brand-logo { width:84px; height:37px; display:block; margin-bottom:8px; }
.brand-name { font-size:22px; font-weight:800; color:#fff; letter-spacing:-0.5px; line-height:1.2; }
.brand-sub { margin-top:4px; font-size:11px; letter-spacing:1.2px; color:var(--accent); font-weight:700; }
[class*="st-key-sidenav"] { gap:4px; }
[class*="st-key-sidenav"] button {
  justify-content:flex-start !important; gap:10px; padding:9px 12px !important; min-height:42px !important;
  border-radius:8px !important; border:none !important; background:transparent !important;
  color:rgba(255,255,255,0.88) !important;
}
[class*="st-key-sidenav"] button > div, [class*="st-key-sidenav"] button [data-testid="stMarkdownContainer"] {
  justify-content:flex-start !important; width:100%; text-align:left;
}
[class*="st-key-sidenav"] button p { font-size:14.5px !important; font-weight:600 !important; color:inherit !important; white-space:nowrap; }
[class*="st-key-sidenav"] button [data-testid="stIconMaterial"] { font-size:20px !important; color:inherit !important; }
[class*="st-key-sidenav"] button:hover { background:rgba(255,255,255,0.09) !important; }
[class*="st-key-sidenav"] button[data-testid^="stBaseButton-primary"] { background:var(--accent) !important; color:#0B3121 !important; }
[class*="st-key-sidenav"] button[data-testid^="stBaseButton-primary"] p { font-weight:800 !important; }

/* ---------------- 헤더 배너 ---------------- */
.hero {
  position:relative; min-height:118px; border-radius:var(--radius); overflow:hidden; border:1px solid var(--line);
  background:
    linear-gradient(90deg, rgba(255,255,255,0.78) 0%, rgba(255,255,255,0.45) 38%, rgba(255,255,255,0) 60%),
    url("__HEADER_PHOTO__") center 78% / cover no-repeat, #EEF5EF;
  display:flex; align-items:center; justify-content:space-between; gap:16px;
  padding:18px 24px; flex-wrap:wrap; margin-bottom:6px;
}
.hero-copy { position:relative; z-index:1; max-width:660px; }
.hero-eyebrow { font-size:11px; font-weight:800; letter-spacing:1.3px; color:var(--secondary); }
.hero-copy h1 { margin:2px 0 0; padding:0; font-size:25px; line-height:1.3; font-weight:800; letter-spacing:-0.6px; }
.hero-copy p { margin:4px 0 0; font-size:13.5px; color:#33503F; }
.hero-meta { position:relative; z-index:1; display:flex; flex-direction:column; gap:6px; align-items:flex-end; }
.hero-badge {
  display:inline-flex; align-items:center; gap:7px; background:rgba(255,255,255,0.95); border:1px solid var(--line);
  border-radius:6px; padding:5px 11px; font-size:12px; color:var(--text); font-variant-numeric:tabular-nums;
}
.hero-badge .ico { width:14px; height:14px; color:var(--secondary); }

/* ---------------- 필터 바·입력 ---------------- */
[data-testid="stForm"], [class*="st-key-toolbar_"] {
  background:var(--card); border:1px solid var(--line); border-radius:var(--radius); padding:10px 16px; box-shadow:var(--shadow);
}
[data-testid="stForm"] [data-testid="stMarkdownContainer"],
[class*="st-key-toolbar_"] [data-testid="stMarkdownContainer"],
[data-testid="stMarkdownContainer"]:has(> .filter-label),
[data-testid="stMarkdownContainer"]:has(> .toolbar-right) {
  margin-bottom:0 !important;
}
.filter-label { display:flex; align-items:center; gap:6px; white-space:nowrap; font-size:13px; font-weight:700; color:var(--sub); line-height:1.2; padding:0; }
.filter-label .ico { width:15px; height:15px; color:var(--secondary); }
[data-baseweb="select"] > div { border-radius:8px !important; background:#fff !important; }
[data-testid^="stBaseButton-primary"] {
  background:var(--primary) !important; border-color:var(--primary) !important; color:#fff !important;
  border-radius:8px !important; min-height:38px; font-weight:700 !important;
}
[data-testid^="stBaseButton-primary"]:hover { background:var(--secondary) !important; border-color:var(--secondary) !important; }
[data-testid^="stBaseButton-secondary"] { border-radius:8px !important; border-color:var(--line) !important; }
.region-pill {
  display:inline-flex; align-items:center; gap:6px; background:var(--tint); color:var(--primary);
  border-radius:6px; padding:7px 12px; font-size:13px; font-weight:700;
}
.toolbar-right { display:flex; justify-content:flex-end; }
[class*="st-key-toolbar_"] [data-testid="stColumn"]:first-child { min-width:84px; flex-shrink:0; }

/* ---------------- KPI ---------------- */
.kpi-card {
  display:flex; align-items:center; gap:13px; background:var(--card); border:1px solid var(--line);
  border-radius:var(--radius); padding:15px 16px; box-shadow:var(--shadow); min-height:104px; height:100%;
}
.kpi-card > div:last-child { min-width:0; flex:1; }
.kpi-icon { width:42px; height:42px; border-radius:8px; background:var(--tint); color:var(--primary); display:flex; align-items:center; justify-content:center; flex-shrink:0; }
.kpi-icon svg { width:22px; height:22px; }
.kpi-label { font-size:12.5px; font-weight:700; color:var(--sub); }
.kpi-value { font-size:25px; line-height:1.3; font-weight:800; letter-spacing:-0.6px; font-variant-numeric:tabular-nums; white-space:nowrap; }
.kpi-unit { font-size:13px; font-weight:600; margin-left:3px; color:var(--sub); }
.kpi-sub { font-size:11.5px; color:var(--sub); line-height:1.4; }

/* ---------------- 카드 ---------------- */
[class*="st-key-card_"] {
  background:var(--card); border:1px solid var(--line); border-radius:var(--radius); box-shadow:var(--shadow);
  padding:0 18px 16px; gap:0.7rem;
}
[class*="st-key-grid_"] [data-testid="stColumn"] > div,
[class*="st-key-grid_"] [data-testid="stColumn"] [data-testid="stLayoutWrapper"]:has(> [class*="st-key-card_"]),
[class*="st-key-grid_"] [data-testid="stColumn"] [data-testid="stLayoutWrapper"]:has(> [class*="st-key-insight_"]),
[class*="st-key-grid_"] [data-testid="stColumn"] [class*="st-key-card_"] { height:100%; }
[class*="st-key-cardhead_"] { border-bottom:1px solid var(--line); padding:9px 0 7px; min-height:48px; justify-content:space-between; }
[class*="st-key-cardhead_"] > [data-testid="stElementContainer"]:first-child { flex:1 1 auto; width:auto !important; }
[class*="st-key-cardhead_"] [data-testid="stMarkdownContainer"] p { margin:0; }
.card-title { display:flex; align-items:center; gap:8px; font-size:14.5px; font-weight:800; color:var(--text); }
.card-title .ico { width:17px; height:17px; color:var(--secondary); }
[class*="st-key-cardhead_"] button { min-height:28px !important; padding:0 4px !important; }
[class*="st-key-cardhead_"] button p { font-size:12px !important; font-weight:700; color:var(--secondary); white-space:nowrap; }
.sub-title { font-size:13.5px; font-weight:800; margin:4px 0 0; }
.stApp [data-testid="stMarkdownContainer"] p.muted-note { font-size:12px; color:var(--sub); margin:0; line-height:1.5; }

/* 범례·순위 */
.legend-list, .rank-list { display:flex; flex-direction:column; gap:2px; }
.legend-row, .rank-row { display:flex; align-items:center; gap:8px; font-size:13px; padding:4px 2px; }
.legend-row .dot { width:10px; height:10px; border-radius:3px; flex-shrink:0; }
.legend-row .name, .rank-row .name { flex:1; }
.legend-row .val, .rank-row .val { font-weight:700; font-variant-numeric:tabular-nums; }
.rank-row + .rank-row { border-top:1px solid var(--line); }
.rank-row .no { width:16px; color:var(--sub); }

/* 인사이트 */
[class*="st-key-insight_"] { background:#E9F3EC; border:1px solid #CFE3D5; border-radius:var(--radius); padding:14px 18px 16px; }
.insight-title { display:flex; align-items:center; gap:8px; font-size:14.5px; font-weight:800; }
.insight-title .ico { width:18px; height:18px; color:var(--primary); }
.insight-tag { margin-left:auto; font-size:10.5px; font-weight:700; color:var(--primary); border:1px solid #A9CCB6; border-radius:4px; padding:1px 7px; }
.insight-item { border-top:1px solid #CFE3D5; padding-top:8px; margin-top:8px; }
.insight-item b { display:block; font-size:13px; color:var(--primary); }
.insight-item span { font-size:12.5px; line-height:1.55; }

.verdict-badge-success, .verdict-badge-warning, .verdict-badge-error { display:inline-block; padding:5px 12px; border-radius:6px; font-weight:800; font-size:13.5px; }
.verdict-badge-success { background:#E6F4EA; color:#0F4624; border:1px solid #7BC195; }
.verdict-badge-warning { background:#FFF4E6; color:#6B3205; border:1px solid #F0C48F; }
.verdict-badge-error { background:#FFE4E1; color:#93000A; border:1px solid #F2A49B; }
.verdict-badge-info { display:inline-block; padding:5px 12px; border-radius:6px; font-weight:800; font-size:13.5px;
  background:#EEF2F6; color:#2F4256; border:1px solid #B9C6D3; }
.verdict-head { font-size:12px; font-weight:800; color:var(--primary); margin:8px 0 6px; }
.wide-row { display:grid; grid-template-columns:1fr 1fr; gap:6px; }
.wide-row div { border:1px solid var(--line); border-radius:8px; padding:8px 10px; background:#fff; }
.wide-row span { display:block; font-size:11.5px; color:var(--sub); }
.wide-row b { display:block; font-size:16px; font-variant-numeric:tabular-nums; }
.wide-row em { font-style:normal; font-size:11.5px; color:var(--secondary); font-weight:700; }
[class*="st-key-exotic_bar_"] { gap:14px; flex-wrap:wrap; }
.radius-note { background:var(--tint); border-left:3px solid var(--secondary); border-radius:6px; padding:8px 10px; margin:-4px 0 8px; }
.radius-note b { display:block; font-size:12.5px; color:var(--primary); }
.radius-note span { display:block; font-size:11.5px; line-height:1.5; margin-top:2px; }
.radius-note em { display:block; font-style:normal; font-size:11px; color:var(--sub); margin-top:3px; }
.step-head { display:flex; align-items:center; gap:7px; flex-wrap:wrap; font-size:13.5px; font-weight:800;
  margin:12px 0 6px; padding-top:10px; border-top:1px solid var(--line); }
.step-head i { font-style:normal; width:20px; height:20px; border-radius:50%; background:var(--primary); color:#fff;
  display:inline-flex; align-items:center; justify-content:center; font-size:11.5px; }
.step-head small { font-size:11px; font-weight:600; color:var(--sub); }
.law-list { list-style:none; padding:0; margin:0; display:flex; flex-direction:column; gap:6px; }
.law-list li { border:1px solid var(--line); border-radius:8px; padding:7px 10px 7px 30px; font-size:12px; line-height:1.5; position:relative; margin:0; }
.law-list li::before { content:"☐"; position:absolute; left:10px; top:6px; color:var(--secondary); }
.law-list b { color:var(--primary); }
.law-list span { display:block; font-size:11px; color:var(--sub); margin-top:2px; }
.stat-row { display:grid; grid-template-columns:repeat(3, 1fr); gap:6px; }
.stat-row div { background:var(--tint); border-radius:8px; padding:8px 4px; text-align:center; }
.stat-row b { display:block; font-size:17px; font-variant-numeric:tabular-nums; color:var(--primary); }
.stat-row span { font-size:11px; color:var(--sub); }
.stTabs [data-baseweb="tab"] { font-weight:700; color:var(--sub); }
.stTabs [aria-selected="true"] { color:var(--primary) !important; }
.stTabs [data-baseweb="tab-highlight"] { background-color:var(--primary); }
.map-legend { display:flex; flex-wrap:wrap; gap:5px 14px; font-size:12px; }
.map-legend span { display:inline-flex; align-items:center; gap:5px; }
.map-legend i { width:10px; height:10px; border-radius:50%; display:inline-block; }

/* 데이터 출처 */
.src-table { width:100%; border-collapse:collapse; font-size:13px; }
.src-table, .src-table tr, .src-table th, .src-table td { border:none !important; background:transparent !important; }
.src-table tr + tr { border-top:1px solid var(--line) !important; }
.src-table th { text-align:left; width:108px; color:var(--sub); font-weight:700; padding:9px 0; vertical-align:top; }
.src-table td { padding:9px 0; line-height:1.55; overflow-wrap:anywhere; }

/* ---------------- 반응형: grid_ 컨테이너 바로 아래 열만 재배치 ---------------- */
@media (max-width:1180px) {
  [class*="st-key-grid_"] > [data-testid="stLayoutWrapper"] > [data-testid="stHorizontalBlock"] { flex-wrap:wrap; }
  [class*="st-key-grid_"] > [data-testid="stLayoutWrapper"] > [data-testid="stHorizontalBlock"] > [data-testid="stColumn"] {
    flex:1 1 calc(50% - 1rem) !important; min-width:min(100%, 300px) !important;
  }
  [class*="st-key-grid_kpi"] > [data-testid="stLayoutWrapper"] > [data-testid="stHorizontalBlock"] > [data-testid="stColumn"] {
    min-width:min(100%, 220px) !important;
  }
  [class*="st-key-grid_spatial"] > [data-testid="stLayoutWrapper"] > [data-testid="stHorizontalBlock"] > [data-testid="stColumn"]:nth-child(2) {
    order:-1; flex-basis:100% !important;
  }
}
@media (max-width:640px) {
  .block-container { padding:3rem 0.9rem 2rem; }
  .hero { background-position:0 0, 35% 78%, 0 0; }
  .hero-meta { align-items:flex-start; }
  .hero-copy h1 { font-size:21px; }
  [class*="st-key-grid_"] > [data-testid="stLayoutWrapper"] > [data-testid="stHorizontalBlock"] > [data-testid="stColumn"] {
    flex-basis:100% !important; min-width:100% !important;
  }
  .toolbar-right { justify-content:flex-start; }
}
</style>
"""
