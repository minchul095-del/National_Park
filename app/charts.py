"""Plotly 시각화 차트 및 공간 지도 컴포넌트 모듈.

UI설계(code1.html, code2.html)의 컬러 팔레트 및 타이포그래피 토큰을 준수한다.
"""

from __future__ import annotations

import pandas as pd
import plotly.graph_objects as go
import pydeck as pdk

# 디자인 시스템 컬러 토큰 (포레스트 그린 대시보드 시안 기준)
COLOR_PRIMARY = "#145C3B"
COLOR_PRIMARY_CONTAINER = "#238253"
COLOR_PRIMARY_MUTED = "#6EBB91"
COLOR_SURFACE_VARIANT = "#EBF4EE"
COLOR_ACCENT = "#F0A859"
COLOR_WARNING = "#C26A1B"
COLOR_TERTIARY = "#A27DCB"
COLOR_SAGE = "#4FA372"
COLOR_OUTLINE = "#DFE9E1"
COLOR_TEXT = "#18392B"
COLOR_TEXT_MUTED = "#718477"
COLOR_BG_CARD = "#FFFFFF"
COLOR_BG_LOW = "#F3F6F3"
COLOR_GRID = "#EDF1EE"

GREEN_SCALE = ["#145C3B", "#238253", "#3A8A5C", "#4FA372", "#6DB88A"]

TAXON_COLORS: dict[str, str] = {
    "포유류": "#3FA66A",
    "관속식물류": "#4A8FD9",
    "미분류(외래꽃사슴)": "#F0A859",
    "조류": "#33B3AE",
    "파충류": "#A27DCB",
    "미분류": "#9AA5A0",
}

# 산림보호구역 유형 묶음 → (표시명, 원천 컬럼 목록, 색상)
ZONE_GROUPS: list[tuple[str, list[str], str]] = [
    ("산림유전자원", ["산림유전자원 보호구역(ha)"], "#145C3B"),
    ("수원함양", ["1종수원함양보호구역(ha)", "2종수원함양보호구역(ha)", "3종수원함양보호구역(ha)"], "#6DB88A"),
    ("경관", ["경관보호구역(ha)"], "#6FB1DE"),
    ("재해방지·생활환경", ["재해방지보호구역(ha)", "생활환경보호구역(ha)"], "#F0A859"),
]

REGION_SHORT: dict[str, str] = {
    "서울특별시": "서울", "부산광역시": "부산", "대구광역시": "대구", "인천광역시": "인천",
    "광주광역시": "광주", "대전광역시": "대전", "울산광역시": "울산", "세종특별자치시": "세종",
    "경기도": "경기", "강원도": "강원", "충청북도": "충북", "충청남도": "충남",
    "전라북도": "전북", "전라남도": "전남", "경상북도": "경북", "경상남도": "경남",
    "제주특별자치도": "제주",
}

# 시도 타일 카토그램 배치 (열, 행) — 대략적인 지리적 위치
REGION_TILES: dict[str, tuple[int, int]] = {
    "서울": (1, 0), "강원": (2, 0),
    "인천": (0, 1), "경기": (1, 1), "충북": (2, 1), "경북": (3, 1),
    "충남": (0, 2), "세종": (1, 2), "대전": (2, 2), "대구": (3, 2), "울산": (4, 2),
    "전북": (1, 3), "경남": (2, 3), "부산": (3, 3),
    "광주": (0, 4), "전남": (1, 4),
    "제주": (0, 5),
}

FONT_FAMILY = "Pretendard Variable, Pretendard, Noto Sans KR, sans-serif"


def _apply_common_layout(fig: go.Figure, height: int = 300) -> go.Figure:
    """모든 Plotly 차트에 공통 폰트·배경·여백 스타일을 적용한다."""
    fig.update_layout(
        height=height,
        margin=dict(l=16, r=20, t=20, b=16),
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        font=dict(family=FONT_FAMILY, color=COLOR_TEXT, size=12),
        hoverlabel=dict(
            bgcolor=COLOR_BG_CARD,
            bordercolor=COLOR_OUTLINE,
            font=dict(family=FONT_FAMILY, color=COLOR_TEXT, size=12),
        ),
    )
    return fig


def create_q1_bar_chart(
    q1_df: pd.DataFrame,
    selected_park: str,
    metric: str = "고유 종수",
) -> go.Figure:
    """Q1: 국립공원별 고유 종수 또는 총 개체수 가로 막대그래프를 생성한다."""
    col, unit = {"총 개체수": ("총 개체수", "개체"), "조사 건수": ("조사 건수", "건")}.get(metric, ("고유 종수", "종"))

    ordered = q1_df.sort_values(by=col, ascending=True)
    colors = [
        COLOR_PRIMARY if park == selected_park else COLOR_PRIMARY_MUTED
        for park in ordered["국립공원"]
    ]
    text_labels = [f"{int(v):,}{unit}" for v in ordered[col]]

    fig = go.Figure(
        go.Bar(
            x=ordered[col],
            y=ordered["국립공원"],
            orientation="h",
            marker=dict(color=colors, line=dict(width=0)),
            text=text_labels,
            textposition="outside",
            cliponaxis=False,
            hovertemplate="<b>%{y}</b><br>" + f"{metric}: " + "%{x:,}" + f"{unit}<extra></extra>",
        )
    )
    fig.update_xaxes(
        showgrid=True,
        gridcolor=COLOR_GRID,
        tickformat=",",
        zeroline=False,
        title_text=f"{col} ({unit})",
    )
    fig.update_yaxes(showgrid=False, tickfont=dict(size=13, color=COLOR_TEXT))
    return _apply_common_layout(fig, height=230)


def create_q2_donut_chart(taxon_df: pd.DataFrame) -> go.Figure:
    """Q2-1: 선택 국립공원의 생물분류별 구성비 도넛 차트를 생성한다."""
    if taxon_df.empty:
        fig = go.Figure()
        fig.add_annotation(text="데이터 없음", showarrow=False, font=dict(size=14, color=COLOR_TEXT_MUTED))
        return _apply_common_layout(fig, height=260)

    colors = [TAXON_COLORS.get(t, COLOR_SAGE) for t in taxon_df["생물분류"]]
    fig = go.Figure(
        go.Pie(
            labels=taxon_df["생물분류"],
            values=taxon_df["조사건수"],
            hole=0.58,
            marker=dict(colors=colors, line=dict(color=COLOR_BG_CARD, width=2)),
            textinfo="percent",
            textposition="inside",
            hovertemplate="<b>%{label}</b><br>조사 건수: %{value:,}건 (%{percent})<extra></extra>",
        )
    )
    fig.update_layout(
        showlegend=True,
        legend=dict(
            orientation="h",
            yanchor="top",
            y=-0.05,
            xanchor="center",
            x=0.5,
            font=dict(size=11),
        ),
    )
    return _apply_common_layout(fig, height=270)


def create_q2_monthly_line_chart(
    months_df: pd.DataFrame,
    peak_month: int,
) -> go.Figure:
    """Q2-2: 2024년 1~11월 월별 조사 건수 추이 꺾은선 그래프를 생성한다."""
    marker_colors = [
        COLOR_ACCENT if int(m) == peak_month else COLOR_PRIMARY
        for m in months_df["조사월"]
    ]
    marker_sizes = [10 if int(m) == peak_month else 6 for m in months_df["조사월"]]

    fig = go.Figure(
        go.Scatter(
            x=months_df["월라벨"],
            y=months_df["조사건수"],
            mode="lines+markers",
            line=dict(color=COLOR_PRIMARY, width=2.5),
            fill="tozeroy",
            fillcolor="rgba(30, 91, 58, 0.08)",
            marker=dict(color=marker_colors, size=marker_sizes, line=dict(color="#FFFFFF", width=1.5)),
            hovertemplate="<b>2024년 %{x}</b><br>조사 건수: %{y:,}건<extra></extra>",
        )
    )
    fig.update_xaxes(showgrid=False)
    fig.update_yaxes(showgrid=True, gridcolor=COLOR_GRID, rangemode="tozero", tickformat=",", title_text="조사 건수 (건)")
    return _apply_common_layout(fig, height=270)


def create_q3_stacked_bar_chart(
    q3_df: pd.DataFrame,
    top_n: int = 8,
) -> go.Figure:
    """Q3: 상위 N개 지역의 산림보호구역 유형별 누적 가로 막대그래프를 생성한다."""
    top_df = q3_df.head(top_n).iloc[::-1].reset_index(drop=True)
    if top_df.empty:
        fig = go.Figure()
        return _apply_common_layout(fig, height=320)

    # 비중(%)과 전체 면적(ha)을 병기해 극소 면적 지역(예: 대구 7 ha, 100%)의 해석 왜곡을 방지
    y_labels = [
        f"{row['지역']} ({row['유전자원비중(%)']:.1f}% · {int(row['전체면적(ha)']):,} ha)"
        for _, row in top_df.iterrows()
    ]

    fig = go.Figure()
    fig.add_trace(
        go.Bar(
            name="산림유전자원",
            y=y_labels,
            x=top_df["산림유전자원 보호구역(ha)"],
            orientation="h",
            marker=dict(color=COLOR_PRIMARY),
            customdata=top_df["유전자원비중(%)"],
            hovertemplate="<b>%{y}</b><br>산림유전자원: %{x:,} ha (비중 %{customdata}%)<extra></extra>",
        )
    )
    fig.add_trace(
        go.Bar(
            name="수원함양(1·2·3종)",
            y=y_labels,
            x=top_df["수원함양합계(ha)"],
            orientation="h",
            marker=dict(color=COLOR_PRIMARY_MUTED),
            hovertemplate="<b>%{y}</b><br>수원함양 합계: %{x:,} ha<extra></extra>",
        )
    )
    fig.add_trace(
        go.Bar(
            name="경관·재해방지·생활환경",
            y=y_labels,
            x=top_df["기타보호구역(ha)"],
            orientation="h",
            marker=dict(color=COLOR_ACCENT),
            hovertemplate="<b>%{y}</b><br>경관·재해방지 등: %{x:,} ha<extra></extra>",
        )
    )
    fig.update_layout(
        barmode="stack",
        legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="left", x=0),
    )
    fig.update_xaxes(showgrid=True, gridcolor=COLOR_GRID, tickformat=",", title_text="면적 (ha)")
    fig.update_yaxes(showgrid=False)
    return _apply_common_layout(fig, height=360)


def _literal(unit: str) -> pdk.types.String:
    """pydeck은 일반 문자열을 JS 식으로 해석하므로 단위 문자열은 리터럴로 감싼다."""
    return pdk.types.String(unit)


def _rgb(hex_color: str, alpha: int = 255) -> list[int]:
    return [int(hex_color[i : i + 2], 16) for i in (1, 3, 5)] + [alpha]


SPATIAL_POINT_COLOR = "#7B4FC9"  # 사용자 추가 지점 (보라)
SPATIAL_PIN_COLOR = "#D32F2F"  # 검토 기준 좌표 (빨강)


def create_spatial_deck(
    park_df: pd.DataFrame,
    in_radius_df: pd.DataFrame,
    center_lat: float,
    center_lon: float,
    radius_m: int,
    extra_points: pd.DataFrame | None = None,
    highlight_df: pd.DataFrame | None = None,
    zoom_step: int = 0,
) -> pdk.Deck:
    """공간 진단 지도 (deck.gl): 공원 전체 기록, 반경 내 기록, 검토 반경, 기준 좌표, 사용자 추가 지점."""
    layers: list[pdk.Layer] = []

    # 1. 검토 반경 (미터 단위 원)
    layers.append(
        pdk.Layer(
            "ScatterplotLayer",
            data=[{"lat": center_lat, "lon": center_lon, "name": f"검토 반경 {radius_m:,} m", "desc": ""}],
            get_position="[lon, lat]",
            get_radius=radius_m,
            radius_units=_literal("meters"),
            filled=True,
            stroked=True,
            get_fill_color=_rgb(COLOR_ACCENT, 38),
            get_line_color=_rgb(COLOR_WARNING, 230),
            line_width_min_pixels=2,
            pickable=False,
        )
    )

    # 2. 반경 밖 공원 전체 기록 (회색)
    valid_park = park_df.dropna(subset=["위도", "경도"])
    if not valid_park.empty:
        base = pd.DataFrame(
            {
                "lat": valid_park["위도"].astype(float),
                "lon": valid_park["경도"].astype(float),
                "name": valid_park["분류명"].astype(str),
                "desc": valid_park["생물분류"].astype(str) + " · " + valid_park["조사위치"].astype(str)
                + " · " + valid_park["개체수"].map("{:,}개체".format),
            }
        )
        layers.append(
            pdk.Layer(
                "ScatterplotLayer", id="all-records", data=base, get_position="[lon, lat]", get_radius=5,
                radius_units=_literal("pixels"), get_fill_color=[120, 130, 125, 120], pickable=True,
            )
        )

    # 3. 반경 내 기록 (분류군별 색상)
    if not in_radius_df.empty:
        inner = pd.DataFrame(
            {
                "lat": in_radius_df["위도"].astype(float),
                "lon": in_radius_df["경도"].astype(float),
                "name": in_radius_df["분류명"].astype(str),
                "desc": in_radius_df["생물분류"].astype(str) + " · 기준 좌표에서 "
                + in_radius_df["거리(m)"].map("{:,.0f} m".format) + " · "
                + in_radius_df["개체수"].map("{:,}개체".format),
                "color": [_rgb(TAXON_COLORS.get(str(t), COLOR_SAGE), 235) for t in in_radius_df["생물분류"]],
            }
        )
        layers.append(
            pdk.Layer(
                "ScatterplotLayer", id="radius-records", data=inner, get_position="[lon, lat]", get_radius=8,
                radius_units=_literal("pixels"), get_fill_color="color", stroked=True,
                get_line_color=[255, 255, 255, 255], line_width_min_pixels=1.5, pickable=True,
            )
        )

    # 3-1. 목록에서 선택한 종의 조사 지점 강조
    if highlight_df is not None and not highlight_df.empty:
        marks = pd.DataFrame(
            {"lat": highlight_df["위도"].astype(float), "lon": highlight_df["경도"].astype(float)}
        )
        layers.append(
            pdk.Layer(
                "ScatterplotLayer", id="highlight", data=marks, get_position="[lon, lat]", get_radius=15,
                radius_units=_literal("pixels"), filled=False, stroked=True,
                get_line_color=[24, 57, 43, 255], line_width_min_pixels=3, pickable=False,
            )
        )

    # 4. 사용자 추가 지점 (보라색 마커 + 이름표)
    if extra_points is not None and not extra_points.empty:
        layers.append(
            pdk.Layer(
                "ScatterplotLayer", data=extra_points, get_position="[lon, lat]", get_radius=10,
                radius_units=_literal("pixels"), get_fill_color=_rgb(SPATIAL_POINT_COLOR), stroked=True,
                get_line_color=[255, 255, 255, 255], line_width_min_pixels=2, pickable=True,
            )
        )
        layers.append(_label_layer(extra_points, SPATIAL_POINT_COLOR))

    # 5. 검토 기준 좌표 (빨간 핀 + 이름표)
    pin = pd.DataFrame(
        [{"lat": center_lat, "lon": center_lon, "name": "검토 기준 좌표",
          "desc": f"위도 {center_lat:.5f} · 경도 {center_lon:.5f}"}]
    )
    layers.append(
        pdk.Layer(
            "ScatterplotLayer", data=pin, get_position="[lon, lat]", get_radius=11,
            radius_units=_literal("pixels"), get_fill_color=_rgb(SPATIAL_PIN_COLOR), stroked=True,
            get_line_color=[255, 255, 255, 255], line_width_min_pixels=3, pickable=True,
        )
    )
    layers.append(_label_layer(pin, SPATIAL_PIN_COLOR))

    zoom = 14.2 if radius_m <= 500 else (13.2 if radius_m <= 1000 else 11.8)
    zoom += zoom_step
    return pdk.Deck(
        layers=layers,
        initial_view_state=pdk.ViewState(latitude=center_lat, longitude=center_lon, zoom=zoom, pitch=0),
        map_provider="carto",
        map_style="light",
        tooltip={
            "html": "<b>{name}</b><br/>{desc}",
            "style": {"backgroundColor": "#FFFFFF", "color": COLOR_TEXT, "fontFamily": FONT_FAMILY,
                      "fontSize": "12px", "border": f"1px solid {COLOR_OUTLINE}", "borderRadius": "8px"},
        },
    )


def _label_layer(points: pd.DataFrame, color: str) -> pdk.Layer:
    """지점 이름표 (한글 표시를 위해 characterSet='auto')."""
    return pdk.Layer(
        "TextLayer",
        data=points,
        get_position="[lon, lat]",
        get_text="name",
        get_size=13,
        get_color=_rgb(color),
        get_pixel_offset=[0, -22],
        font_family=pdk.types.String("'Pretendard Variable', Pretendard, 'Noto Sans KR', sans-serif"),
        font_weight=700,
        character_set=pdk.types.String("auto"),
        background=True,
        get_background_color=[255, 255, 255, 230],
        background_padding=[6, 3, 6, 3],
    )


# ---------------------------------------------------------------------------
# 메인 대시보드(개요) 차트
# ---------------------------------------------------------------------------


def _empty_figure(height: int, message: str = "조건에 해당하는 데이터가 없습니다") -> go.Figure:
    fig = go.Figure()
    fig.add_annotation(
        text=message, showarrow=False, x=0.5, y=0.5, xref="paper", yref="paper",
        font=dict(size=13, color=COLOR_TEXT_MUTED),
    )
    fig.update_xaxes(visible=False)
    fig.update_yaxes(visible=False)
    return _apply_common_layout(fig, height=height)


def create_top_species_bar(top_df: pd.DataFrame, height: int = 250) -> go.Figure:
    """출현 기록 상위 5개 생물종 가로 막대 (1위가 가장 진한 녹색)."""
    if top_df.empty:
        return _empty_figure(height)
    ordered = top_df.iloc[::-1].reset_index(drop=True)
    n = len(ordered)
    colors = [GREEN_SCALE[min(n - 1 - i, len(GREEN_SCALE) - 1)] for i in range(n)]
    fig = go.Figure(
        go.Bar(
            x=ordered["건수"],
            y=ordered["분류명"],
            orientation="h",
            marker=dict(color=colors, line=dict(width=0)),
            text=[f"{int(v):,}" for v in ordered["건수"]],
            textposition="outside",
            textfont=dict(size=12, color=COLOR_TEXT),
            cliponaxis=False,
            customdata=ordered["생물분류"],
            hovertemplate="<b>%{y}</b> (%{customdata})<br>출현 기록: %{x:,}건<extra></extra>",
            width=0.55,
        )
    )
    fig.update_xaxes(
        showgrid=True, gridcolor=COLOR_GRID, zeroline=False, tickformat=",",
        title=dict(text="출현 건수", font=dict(size=11, color=COLOR_TEXT_MUTED)),
        range=[0, float(ordered["건수"].max()) * 1.18],
    )
    fig.update_yaxes(showgrid=False, tickfont=dict(size=13, color=COLOR_TEXT), ticksuffix="  ")
    fig = _apply_common_layout(fig, height=height)
    fig.update_layout(margin=dict(l=8, r=16, t=8, b=8), bargap=0.35)
    return fig


def create_taxon_donut(taxon_df: pd.DataFrame, height: int = 240) -> go.Figure:
    """분류군별 구성비 도넛 (가운데 총 건수, 범례는 HTML로 별도 표시)."""
    if taxon_df.empty:
        return _empty_figure(height)
    total = int(taxon_df["조사건수"].sum())
    fig = go.Figure(
        go.Pie(
            labels=taxon_df["생물분류"],
            values=taxon_df["조사건수"],
            hole=0.62,
            sort=False,
            direction="clockwise",
            marker=dict(
                colors=[TAXON_COLORS.get(t, COLOR_SAGE) for t in taxon_df["생물분류"]],
                line=dict(color=COLOR_BG_CARD, width=2),
            ),
            textinfo="none",
            hovertemplate="<b>%{label}</b><br>%{value:,}건 (%{percent})<extra></extra>",
        )
    )
    fig.add_annotation(
        text=f"총<br><b style='font-size:16px;color:{COLOR_TEXT}'>{total:,}건</b>",
        showarrow=False, x=0.5, y=0.5, xref="paper", yref="paper",
        font=dict(size=11.5, color=COLOR_TEXT_MUTED),
    )
    fig = _apply_common_layout(fig, height=height)
    fig.update_layout(showlegend=False, margin=dict(l=4, r=4, t=4, b=4))
    return fig


def _mix_hex(c1: str, c2: str, t: float) -> str:
    """두 HEX 색상을 t(0~1) 비율로 선형 보간한다."""
    a = [int(c1[i : i + 2], 16) for i in (1, 3, 5)]
    b = [int(c2[i : i + 2], 16) for i in (1, 3, 5)]
    return "#" + "".join(f"{round(x + (y - x) * t):02X}" for x, y in zip(a, b))


def create_region_tile_map(
    share_df: pd.DataFrame,
    height: int = 270,
    metric: str = "면적비중(%)",
    selected: list[str] | None = None,
) -> go.Figure:
    """시도별 산림보호구역 타일 지도 (진할수록 선택 지표 값이 큼). 선택 지역은 주황 테두리."""
    if share_df.empty:
        return _empty_figure(height)
    max_value = float(share_df[metric].max()) or 1.0
    fig = go.Figure()
    xs, ys, labels, hovers = [], [], [], []
    for _, row in share_df.iterrows():
        short = REGION_SHORT.get(str(row["지역"]), str(row["지역"]))
        if short not in REGION_TILES:
            continue
        col, r = REGION_TILES[short]
        share = float(row["면적비중(%)"])
        value = float(row[metric])
        t = (value / max_value) ** 0.6 if value > 0 else 0.0
        fill = _mix_hex("#E8F3EC", "#145C3B", t)
        fig.add_shape(
            type="rect", x0=col + 0.05, x1=col + 0.95, y0=-r - 0.95, y1=-r - 0.05,
            fillcolor=fill, layer="below",
            line=dict(color=COLOR_ACCENT, width=4) if row["지역"] in (selected or []) else dict(color="#FFFFFF", width=2),
        )
        fig.add_annotation(
            x=col + 0.5, y=-r - 0.5, text=f"<b>{short}</b>", showarrow=False,
            font=dict(size=11, color="#FFFFFF" if t > 0.55 else COLOR_TEXT),
        )
        xs.append(col + 0.5)
        ys.append(-r - 0.5)
        labels.append(short)
        hovers.append(
            f"<b>{row['지역']}</b><br>전체 {int(row['전체면적(ha)']):,} ha · 시도 합계 대비 {share:.1f}%"
            f"<br>산림유전자원 {int(row['산림유전자원 보호구역(ha)']):,} ha ({row['유전자원비중(%)']:.1f}%)"
        )
    fig.add_trace(
        go.Scatter(
            x=xs, y=ys, mode="markers",
            marker=dict(size=34, symbol="square", opacity=0),
            hovertext=hovers, hoverinfo="text", showlegend=False,
        )
    )
    fig.update_xaxes(visible=False, range=[-0.1, 5.1], fixedrange=True)
    fig.update_yaxes(visible=False, range=[-6.1, 0.1], fixedrange=True, scaleanchor="x", scaleratio=1)
    fig = _apply_common_layout(fig, height=height)
    fig.update_layout(margin=dict(l=0, r=0, t=0, b=0))
    return fig


def create_monthly_taxon_lines(pivot: pd.DataFrame, height: int = 240) -> go.Figure:
    """월별 상위 분류군 조사 건수 꺾은선 그래프."""
    if pivot.empty or pivot.shape[1] == 0:
        return _empty_figure(height)
    fig = go.Figure()
    x_labels = [f"{m}월" for m in pivot.index]
    for taxon in pivot.columns:
        color = TAXON_COLORS.get(str(taxon), COLOR_SAGE)
        fig.add_trace(
            go.Scatter(
                x=x_labels, y=pivot[taxon], name=str(taxon), mode="lines+markers",
                line=dict(color=color, width=2.4),
                marker=dict(size=7, color=color, line=dict(color="#FFFFFF", width=1.5)),
                hovertemplate=f"<b>{taxon}</b><br>" + "2024년 %{x}: %{y:,}건<extra></extra>",
            )
        )
    fig.update_xaxes(showgrid=False, showline=True, linecolor="#C9D3CD")
    fig.update_yaxes(showgrid=True, gridcolor=COLOR_GRID, rangemode="tozero", tickformat=",",
                     showline=True, linecolor="#C9D3CD", title_text="조사 건수 (건)")
    fig = _apply_common_layout(fig, height=height)
    fig.update_layout(
        margin=dict(l=8, r=12, t=30, b=8),
        legend=dict(orientation="h", yanchor="bottom", y=1.0, xanchor="center", x=0.5,
                    font=dict(size=12), itemsizing="constant"),
        hovermode="x unified",
    )
    return fig


def create_region_zone_columns(share_df: pd.DataFrame, top_n: int = 5, height: int = 240) -> go.Figure:
    """면적 상위 N개 시도의 산림보호구역 유형별 세로 누적 막대."""
    top = share_df.head(top_n)
    if top.empty:
        return _empty_figure(height)
    x = [REGION_SHORT.get(str(r), str(r)) for r in top["지역"]]
    fig = go.Figure()
    for name, cols, color in ZONE_GROUPS:
        values = top[cols].sum(axis=1)
        fig.add_trace(
            go.Bar(
                x=x, y=values, name=name, marker=dict(color=color, line=dict(width=0)),
                hovertemplate=f"<b>%{{x}}</b><br>{name}: " + "%{y:,} ha<extra></extra>",
            )
        )
    fig.update_xaxes(showgrid=False, showline=True, linecolor="#C9D3CD", tickfont=dict(size=12))
    fig.update_yaxes(showgrid=True, gridcolor=COLOR_GRID, tickformat=",", ticksuffix=" ha",
                     showline=True, linecolor="#C9D3CD")
    fig = _apply_common_layout(fig, height=height)
    fig.update_layout(
        barmode="stack", bargap=0.45,
        margin=dict(l=8, r=12, t=30, b=8),
        legend=dict(orientation="h", yanchor="bottom", y=1.0, xanchor="center", x=0.5,
                    font=dict(size=12), itemsizing="constant", traceorder="normal"),
    )
    return fig
