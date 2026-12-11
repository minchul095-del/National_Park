"""산림지킴이: 국립공원·산림보호구역 통합 보전 현황 대시보드 (Streamlit 메인 앱)."""

from __future__ import annotations

import html
import sys
from pathlib import Path

# `streamlit run app/main.py` 실행 시 sys.path에는 app/ 디렉토리만 등록되므로,
# `app.*` 패키지 import가 가능하도록 프로젝트 루트를 경로에 추가한다.
_PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(_PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(_PROJECT_ROOT))

import pandas as pd  # noqa: E402
import streamlit as st  # noqa: E402

from app.analytics import (  # noqa: E402
    ALL_PARKS_LABEL,
    ALL_TAXA_LABEL,
    EXOTIC_LABEL,
    PERIOD_OPTIONS,
    RADIUS_CONTEXT,
    RADIUS_DISCLAIMER,
    apply_exotic_filter,
    build_dashboard_insights,
    build_extra_points,
    build_legal_checklist,
    build_review_summary,
    evaluate_pre_verdict,
    exotic_basis_label,
    exotic_mask,
    filter_bio_records,
    filter_by_radius_and_taxon,
    get_monthly_taxon_trend,
    get_park_coordinate_presets,
    get_park_kpi,
    get_period_months,
    get_q1_park_comparison,
    get_q2_monthly_trend,
    get_q2_taxonomic_distribution,
    get_q3_forest_zones,
    get_region_area_share,
    get_top_species,
    legal_basis_lines,
    parse_coordinate_text,
    radius_label_text,
    verdict_rule_lines,
)
from app.charts import (  # noqa: E402
    REGION_SHORT,
    SPATIAL_PIN_COLOR,
    SPATIAL_POINT_COLOR,
    TAXON_COLORS,
    create_monthly_taxon_lines,
    create_q1_bar_chart,
    create_q2_donut_chart,
    create_q2_monthly_line_chart,
    create_q3_stacked_bar_chart,
    create_region_tile_map,
    create_region_zone_columns,
    create_spatial_deck,
    create_taxon_donut,
    create_top_species_bar,
)
from app.components import (  # noqa: E402
    card,
    csv_button,
    filter_label,
    insight_panel,
    kpi_row,
    note,
    render_header,
    render_sidebar,
)
from app.data_loader import (  # noqa: E402
    DEFAULT_BIO_PATH,
    DEFAULT_FOREST_ZONE_PATH,
    DataLoadError,
    load_bio_data,
    load_forest_zone_data,
)
from app.theme import global_css, icon  # noqa: E402

# 산림보호구역 관할 구분 필터 (analytics 내부 값 → 화면 표시 라벨)
REGION_SCOPE_LABELS: dict[str, str] = {
    "전체": "전체 (국유림 지방청 + 시도별)",
    "공사유림·타부처국유림(시도별)": "공사유림·타부처국유림 (시도별)",
    "산림청소관국유림(지방청별)": "산림청소관국유림 (지방청별)",
}
PLOTLY_CONFIG = {"displayModeBar": False}
FOREST_DATE = "2021.12.31"
ZONE_COLUMNS = [
    "산림유전자원 보호구역(ha)", "1종수원함양보호구역(ha)", "2종수원함양보호구역(ha)",
    "3종수원함양보호구역(ha)", "경관보호구역(ha)", "재해방지보호구역(ha)", "생활환경보호구역(ha)",
]
RECORD_COLUMNS = ["국립공원", "생물분류", "분류명", "종명", "조사위치", "조사주소", "조사일자", "개체수", "위도", "경도"]
Q3_DISPLAY_COLUMNS: list[str] = [
    "지역", "유전자원비중(%)", "산림유전자원 보호구역(ha)", "전체면적(ha)",
    "수원함양합계(ha)", "기타보호구역(ha)", "분류",
]

st.set_page_config(
    page_title="산림지킴이 · 국립공원·산림보호구역 통합 보전 현황",
    page_icon="🌲",
    layout="wide",
    initial_sidebar_state="auto",
)


def _survey_period(df: pd.DataFrame) -> str:
    dates = df["조사일자"].dropna()
    return f"{dates.min().replace('-', '.')} ~ {dates.max().replace('-', '.')}" if len(dates) else "기간 정보 없음"


def _park_toolbar(
    key: str,
    park_options: list[str],
    bio_df: pd.DataFrame,
    forest_df: pd.DataFrame,
) -> str:
    """하위 화면 상단의 대상 국립공원 선택 바. 선택값은 화면 간에 유지된다."""
    current = st.session_state.get("active_park", park_options[0])
    with st.container(key=f"toolbar_{key}"):
        cols = st.columns([0.8, 2.2, 5.6], gap="small", vertical_alignment="center")
        with cols[0]:
            filter_label("pin", "국립공원")
        park = cols[1].selectbox(
            "대상 국립공원",
            park_options,
            index=park_options.index(current) if current in park_options else 0,
            key=f"park_select_{key}",
            label_visibility="collapsed",
        )
        st.session_state["active_park"] = park
        kpi = get_park_kpi(bio_df, forest_df, park)
        cols[2].markdown(
            f"<div class='toolbar-right'><span class='region-pill'>{icon('shield')}연계 권역: "
            f"{html.escape(kpi['local_region'])} · {html.escape(kpi['agency_region'])}</span></div>",
            unsafe_allow_html=True,
        )
    return park


def _exotic_toggle(key: str, exotic_count: int) -> bool:
    """외래종(미분류 보정분) 제외 토글. 값은 화면 간에 유지되며 기본값은 False(전체 포함)."""
    with st.container(key=f"exotic_bar_{key}", horizontal=True, vertical_alignment="center"):
        exclude = st.toggle(
            f"{EXOTIC_LABEL} 제외",
            value=st.session_state.get("exclude_exotic", False),
            key=f"exotic_{key}",
            help="생물분류가 비어 '미분류'로 보정된 외래꽃사슴 기록은 보전 대상종이 아니라 관리 대상 외래종입니다. "
                 "켜면 이 기록을 빼고 KPI·차트·표·판정·요약 문안을 다시 계산합니다.",
        )
        st.session_state["exclude_exotic"] = exclude
        if exotic_count:
            state = "제외됨" if exclude else "포함"
            note(f"현재 조건의 미분류(외래꽃사슴) {exotic_count:,}건 {state} · {exotic_basis_label(exclude)}")
        else:
            note(f"현재 조건에는 미분류(외래꽃사슴) 기록이 없습니다 · {exotic_basis_label(exclude)}")
    return exclude


def _exotic_note(count: int, exclude: bool) -> str:
    if not count:
        return ""
    return f"미분류(외래꽃사슴) {count:,}건 {'제외' if exclude else '포함'}"


# ---------------------------------------------------------------------------
# 1. 대시보드
# ---------------------------------------------------------------------------
def _render_overview(bio_df: pd.DataFrame, forest_df: pd.DataFrame, park_options: list[str]) -> None:
    render_header(
        "대시보드",
        "국립공원 생물자원과 산림보호구역 지정 현황을 한눈에 확인합니다.",
        [f"생물자원 조사 {_survey_period(bio_df)}", f"보호구역 기준일 {FOREST_DATE}"],
    )

    applied = st.session_state.setdefault(
        "applied_filters",
        {"period": "2024년 전체", "park": ALL_PARKS_LABEL, "taxon": ALL_TAXA_LABEL},
    )
    period_opts = list(PERIOD_OPTIONS)
    park_opts = [ALL_PARKS_LABEL, *park_options]
    taxon_opts = [ALL_TAXA_LABEL, *bio_df["생물분류"].value_counts().index.tolist()]

    with st.form("overview_filters", border=False):
        cols = st.columns([0.8, 1.6, 0.8, 1.6, 0.8, 1.6, 1.2], gap="small", vertical_alignment="center")
        with cols[0]:
            filter_label("calendar", "조회 기간")
        period = cols[1].selectbox(
            "조회 기간", period_opts, index=period_opts.index(applied["period"]), label_visibility="collapsed"
        )
        with cols[2]:
            filter_label("pin", "국립공원")
        park = cols[3].selectbox(
            "국립공원", park_opts, index=park_opts.index(applied["park"]), label_visibility="collapsed"
        )
        with cols[4]:
            filter_label("tree", "분류군")
        taxon = cols[5].selectbox(
            "분류군", taxon_opts, index=taxon_opts.index(applied["taxon"]), label_visibility="collapsed"
        )
        submitted = cols[6].form_submit_button(
            "조회하기", type="primary", icon=":material/search:", width="stretch"
        )
    if submitted:
        applied.update(period=period, park=park, taxon=taxon)
        if park != ALL_PARKS_LABEL:
            st.session_state["active_park"] = park

    records_all = filter_bio_records(bio_df, applied["period"], applied["park"], applied["taxon"])
    n_exotic = int(exotic_mask(records_all).sum())
    exclude = _exotic_toggle("ov", n_exotic)
    records = apply_exotic_filter(records_all, exclude)
    months = get_period_months(applied["period"])
    region_share = get_region_area_share(forest_df)
    scope_label = applied["park"] if applied["park"] != ALL_PARKS_LABEL else "전체 국립공원"
    if applied["taxon"] != ALL_TAXA_LABEL:
        scope_label += f" {applied['taxon']}"
    if exclude:
        scope_label += " (외래종 제외)"

    kpi_row("ov", [
        ("mountain", "조사 국립공원", f"{records['국립공원'].nunique():,}", "개", "조회 조건에 기록이 있는 공원"),
        ("leaf", "생물자원 출현 기록", f"{len(records):,}", "건", " · ".join(x for x in [_exotic_note(n_exotic, exclude), f"누적 {int(records['개체수'].sum()):,}개체"] if x)),
        ("paw", "출현 생물종", f"{records['분류명'].nunique():,}", "종", "분류명 기준 중복 제외"),
        ("trees", "산림보호구역 면적", f"{int(forest_df['전체면적(ha)'].sum()):,}", "ha", "전국 지방청·시도 합계"),
    ])

    with st.container(key="grid_ov1"):
        c1, c2, c3 = st.columns([1.2, 1.1, 1.2], gap="small")
    with c1, card("top5", "생물자원 출현 TOP 5", "bars", more="국립공원 생물자원"):
        st.plotly_chart(create_top_species_bar(get_top_species(records), height=300), config=PLOTLY_CONFIG, key="ov_top5")
        note(f"{scope_label} · 단위: 출현 기록 건수")

    with c2, card("taxon", "분류군별 구성비", "pie", more="국립공원 생물자원"):
        taxon_counts = records["생물분류"].value_counts()
        taxon_df = pd.DataFrame({"생물분류": taxon_counts.index, "조사건수": taxon_counts.values})
        st.plotly_chart(create_taxon_donut(taxon_df, height=170), config=PLOTLY_CONFIG, key="ov_donut")
        total = int(taxon_df["조사건수"].sum())
        rows = "".join(
            f"<div class='legend-row'><span class='dot' style='background:{TAXON_COLORS.get(t, '#9AA5A0')}'></span>"
            f"<span class='name'>{html.escape(t)}</span><span class='val'>{n / total * 100:.1f}%</span></div>"
            for t, n in zip(taxon_df["생물분류"], taxon_df["조사건수"])
        ) if total else ""
        st.markdown(f"<div class='legend-list'>{rows}</div>", unsafe_allow_html=True)

    with c3, card("region", "시도별 산림보호구역 비중", "shield", more="산림보호구역"):
        m1, m2 = st.columns([1.05, 1], vertical_alignment="center")
        with m1:
            st.plotly_chart(create_region_tile_map(region_share, height=230), config=PLOTLY_CONFIG, key="ov_tiles")
        with m2:
            rows = "".join(
                f"<div class='rank-row'><span class='no'>{i}</span>"
                f"<span class='name'>{html.escape(REGION_SHORT.get(str(r['지역']), str(r['지역'])))}</span>"
                f"<span class='val'>{r['면적비중(%)']:.1f}%</span></div>"
                for i, (_, r) in enumerate(region_share.head(5).iterrows(), start=1)
            )
            st.markdown(f"<div class='rank-list'>{rows}</div>", unsafe_allow_html=True)
        note("공사유림·타부처국유림 17개 시도 면적 합계 대비 비율 · 진할수록 비중이 큼")

    with st.container(key="grid_ov2"):
        b1, b2, b3 = st.columns([1.2, 1.1, 1.2], gap="small")
    with b1, card("trend", "월별 생물자원 조사 추이", "trend", more="국립공원 생물자원"):
        st.plotly_chart(
            create_monthly_taxon_lines(get_monthly_taxon_trend(records, months), height=330),
            config=PLOTLY_CONFIG, key="ov_trend",
        )
        note("2024년 월별 조사 건수 · 상위 3개 분류군")

    with b2, card("zones", "지역별 보호구역 유형 비교", "pin", more="산림보호구역"):
        st.plotly_chart(create_region_zone_columns(region_share, height=330), config=PLOTLY_CONFIG, key="ov_zones")
        note(f"면적 상위 5개 시도 · 단위: ha · {FOREST_DATE} 기준 (조회 필터 미적용)")

    with b3:
        insight_panel("main", "분석 인사이트", build_dashboard_insights(records, region_share, scope_label))


# ---------------------------------------------------------------------------
# 2. 국립공원 생물자원
# ---------------------------------------------------------------------------
def _style_q1_table(q1_df: pd.DataFrame, selected_park: str):
    """순위표: 천 단위 쉼표·단위 표기 및 선택 공원 행 강조."""
    table = q1_df.copy()
    table.insert(0, "순위", range(1, len(table) + 1))

    def _highlight(row: pd.Series) -> list[str]:
        if row["국립공원"] == selected_park:
            return ["background-color: #EBF4EE; color: #145C3B; font-weight: 700"] * len(row)
        return [""] * len(row)

    return table.style.apply(_highlight, axis=1).format(
        {"고유 종수": "{:,}종", "조사 건수": "{:,}건", "총 개체수": "{:,}개체"}
    )


def _render_bio_page(bio_df: pd.DataFrame, forest_df: pd.DataFrame, park_options: list[str]) -> None:
    render_header(
        "국립공원 생물자원",
        "공원별 종 다양성과 개체수, 분류군 구성, 월별 조사 추이를 비교합니다.",
        [f"조사 {_survey_period(bio_df)}", f"전체 {len(bio_df):,}건 · {len(park_options)}개 공원"],
    )
    selected_park = _park_toolbar("bio", park_options, bio_df, forest_df)
    n_exotic = int(exotic_mask(bio_df.loc[bio_df["국립공원"] == selected_park]).sum())
    exclude = _exotic_toggle("bio", n_exotic)
    bio_view = apply_exotic_filter(bio_df, exclude)
    kpi = get_park_kpi(bio_view, forest_df, selected_park)
    park_df = bio_view.loc[bio_view["국립공원"] == selected_park]

    species_sub = "분류명 기준 중복 제외"
    if kpi.get("unclassified_species", 0) > 0:
        species_sub += f" · 미분류 {kpi['unclassified_species']}종 포함"
    kpi_row("bio", [
        ("paw", "고유 생물종 수", f"{kpi['unique_species']:,}", "종", species_sub),
        ("leaf", "총 개체수", f"{kpi['total_individuals']:,}", "개체",
         f"{kpi['top_taxon']} 기록 최다 ({kpi['top_taxon_pct']:.1f}%)"),
        ("search", "조사 건수", f"{kpi['record_count']:,}", "건", " · ".join(x for x in [_exotic_note(n_exotic, exclude), f"조사 위치 {park_df['조사위치'].nunique():,}곳"] if x)),
        ("shield", "관할 시도 유전자원 비중", f"{kpi['local_genetic_pct']:.1f}", "%",
         f"{kpi['local_region']} {kpi['local_total_ha']:,} ha 중 · {kpi['agency_region']} {kpi['agency_genetic_pct']:.1f}%"),
    ])

    taxon_df = get_q2_taxonomic_distribution(bio_view, selected_park)
    months_df, q2_meta = get_q2_monthly_trend(bio_view, selected_park)

    with st.container(key="grid_bio1"):
        col_taxon, col_month = st.columns([5, 7], gap="small")
    with col_taxon, card("q2", f"{selected_park} 분류군별 구성비", "pie"):
        st.plotly_chart(create_q2_donut_chart(taxon_df), config=PLOTLY_CONFIG, key="q2_donut_chart")
        note(" · ".join(
            f"{r['생물분류']} {int(r['조사건수']):,}건({r['비중(%)']:.1f}%)" for _, r in taxon_df.iterrows()
        ))
    with col_month, card("month", f"{selected_park} 월별 조사 추이 · {q2_meta['peak_label']}", "trend"):
        st.plotly_chart(
            create_q2_monthly_line_chart(months_df, q2_meta["peak_month"]), config=PLOTLY_CONFIG, key="q2_line_chart"
        )
        note("2024년 1~11월 조사 건수 (기록이 없는 달은 0건) · 주황 점이 정점 월")

    with st.container(key="grid_bio2"):
        col_q1, col_find = st.columns([7, 5], gap="small")
    with col_q1, card("q1", "국립공원별 비교", "bars"):
        metric = st.radio(
            "비교 지표", ["고유 종수", "총 개체수", "조사 건수"], horizontal=True,
            key="q1_metric_radio", label_visibility="collapsed",
        )
        q1_df = get_q1_park_comparison(bio_view, sort_by=metric)
        st.plotly_chart(create_q1_bar_chart(q1_df, selected_park, metric=metric), config=PLOTLY_CONFIG, key="q1_bar_chart")
        st.dataframe(_style_q1_table(q1_df, selected_park), width="stretch", hide_index=True, key="q1_table")
        note("진한 막대·강조 행이 선택한 공원입니다. 공원별 조사 건수 차이가 커 단순 우열 비교는 어렵습니다.")
    with col_find:
        top = get_top_species(park_df, top_n=3)
        individuals = park_df.groupby("분류명")["개체수"].sum().sort_values(ascending=False)
        insight_panel("bio", "분석 결과 요약", [
            ("기록이 많은 종", ", ".join(f"{r['분류명']} {int(r['건수']):,}건" for _, r in top.iterrows())),
            ("개체수가 많은 종", ", ".join(f"{n} {int(v):,}개체" for n, v in individuals.head(3).items())),
            ("조사 시기", q2_meta["insight"]),
            ("해석 주의", "조사 지점·횟수가 공원과 월마다 달라, 수치 차이가 실제 서식 밀도 차이를 뜻하지는 않습니다."),
        ])

    with card("records", f"{selected_park} 상세 조사 데이터", "doc"):
        f1, f2, f3 = st.columns([2, 2, 3])
        taxa = f1.multiselect("분류군", sorted(park_df["생물분류"].unique()), key="rec_taxa", placeholder="전체")
        months = f2.multiselect(
            "조사월", sorted(int(m) for m in park_df["조사월"].dropna().unique()), key="rec_months",
            placeholder="전체", format_func=lambda m: f"{m}월",
        )
        query = f3.text_input("종 이름·조사 위치 검색", key="rec_query", placeholder="예: 꽃사슴").strip()
        view = park_df
        if taxa:
            view = view.loc[view["생물분류"].isin(taxa)]
        if months:
            view = view.loc[view["조사월"].isin(months)]
        if query:
            view = view.loc[
                view["분류명"].str.contains(query, case=False, regex=False, na=False)
                | view["조사위치"].str.contains(query, case=False, regex=False, na=False)
            ]
        if view.empty:
            st.info("조건에 맞는 조사 기록이 없습니다. 분류군·조사월·검색어를 바꿔 보세요.")
        else:
            st.dataframe(view[RECORD_COLUMNS].drop(columns="국립공원"), width="stretch", height=320, hide_index=True)
        d1, d2 = st.columns(2)
        with d1:
            csv_button(f"현재 목록 CSV ({len(view):,}건)", view[RECORD_COLUMNS],
                       f"{selected_park}_생물자원_필터결과_{'외래종제외' if exclude else '전체'}_2024.csv", "download_filtered_csv",
                       width="stretch", disabled=view.empty)
        with d2:
            csv_button(f"{selected_park} 전체 CSV ({len(park_df):,}건)", park_df[RECORD_COLUMNS],
                       f"{selected_park}_생물자원_{'외래종제외' if exclude else '전체'}_2024.csv", "download_park_csv",
                       type="primary", width="stretch")
        note("분류군·조사월·검색 조건은 이 표와 '현재 목록 CSV'에만 적용됩니다.")

    with card("summary", "환경영향평가 초기 협의 기초 요약", "doc"):
        st.code(build_review_summary(kpi, q2_meta, exclude_exotic=exclude, exotic_count=n_exotic),
                language=None, wrap_lines=True)
        note("선택 공원·연계 권역 수치로 자동 생성한 문안입니다. 우측 상단 아이콘으로 복사할 수 있습니다.")


# ---------------------------------------------------------------------------
# 3. 산림보호구역
# ---------------------------------------------------------------------------
def _style_q3_table(q3_df: pd.DataFrame, linked_regions: set[str]):
    """비교표: 천 단위 쉼표·비중(%) 표기 및 선택 공원 연계 시도·지방청 행 강조."""
    table = q3_df[Q3_DISPLAY_COLUMNS].copy()
    table.insert(0, "순위", range(1, len(table) + 1))
    table.insert(1, "연계", table["지역"].apply(lambda r: "◀ 연계" if r in linked_regions else ""))

    def _highlight(row: pd.Series) -> list[str]:
        if row["지역"] in linked_regions:
            return ["background-color: #FFF4E6; color: #6B3205; font-weight: 700"] * len(row)
        return [""] * len(row)

    fmt = {c: "{:,} ha" for c in Q3_DISPLAY_COLUMNS if c.endswith("(ha)")}
    fmt["유전자원비중(%)"] = "{:.1f}%"
    return table.style.apply(_highlight, axis=1).format(fmt)


def _render_forest_page(bio_df: pd.DataFrame, forest_df: pd.DataFrame, park_options: list[str]) -> None:
    render_header(
        "산림보호구역",
        "전국 지정 현황, 유형별 면적, 지역 간 비교와 산림유전자원보호구역 통계를 확인합니다.",
        [f"기준일 {FOREST_DATE}", f"산림청 지정현황 · {len(forest_df)}개 권역"],
    )
    selected_park = _park_toolbar("forest", park_options, bio_df, forest_df)
    kpi = get_park_kpi(bio_df, forest_df, selected_park)
    linked_regions = {kpi["local_region"], kpi["agency_region"]}
    region_share = get_region_area_share(forest_df)
    total = int(forest_df["전체면적(ha)"].sum())
    genetic = int(forest_df["산림유전자원 보호구역(ha)"].sum())
    first = region_share.iloc[0]

    kpi_row("forest", [
        ("trees", "전국 산림보호구역", f"{total:,}", "ha", "지방청 5 + 시도 17"),
        ("shield", "산림유전자원보호구역", f"{genetic:,}", "ha", f"전국 보호구역의 {genetic / total * 100:.1f}%"),
        ("mountain", "시도 면적 1위", REGION_SHORT.get(str(first["지역"]), str(first["지역"])), "",
         f"{int(first['전체면적(ha)']):,} ha · 시도 합계의 {first['면적비중(%)']:.1f}%"),
        ("pin", f"{selected_park} 연계 시도", REGION_SHORT.get(kpi["local_region"], kpi["local_region"]), "",
         f"지방청: {kpi['agency_region']}"),
    ])

    # 유형별 전국 면적
    type_totals = forest_df[ZONE_COLUMNS].sum().sort_values(ascending=False)
    type_df = pd.DataFrame({
        "분류명": [c.replace("(ha)", "") for c in type_totals.index],
        "생물분류": "보호구역 유형",
        "건수": type_totals.values,
    })
    with st.container(key="grid_fr1"):
        t1, t2 = st.columns(2, gap="small")
    with t1, card("types", "보호구역 유형별 전국 면적", "bars"):
        fig = create_top_species_bar(type_df, height=290)
        fig.update_xaxes(title_text="면적 (ha)")
        fig.update_traces(hovertemplate="<b>%{y}</b><br>%{x:,} ha<extra></extra>")
        st.plotly_chart(fig, config=PLOTLY_CONFIG, key="fp_types")
        note("지방청 국유림과 시도 공사유림·타부처국유림 합계")
    with t2, card("zones2", "면적 상위 5개 시도 유형 비교", "bars"):
        st.plotly_chart(create_region_zone_columns(region_share, height=290), config=PLOTLY_CONFIG, key="fp_zones")
        note("단위: ha · 공사유림·타부처국유림 기준")

    # 지도 기반 지역 비교
    with st.container(key="grid_fr2"):
        m1, m2 = st.columns([5, 7], gap="small")
    defaults = [r for r in (kpi["local_region"], str(first["지역"])) if r in set(region_share["지역"])]
    with m2, card("compare", "선택 지역 비교", "pin"):
        picked = st.multiselect(
            "비교할 시도 (최대 5개, 지도에 테두리로 표시)", region_share["지역"].tolist(),
            default=list(dict.fromkeys(defaults)), key=f"fp_pick_{selected_park}", max_selections=5,
        )
        if not picked:
            st.info("비교할 시도를 1개 이상 선택해 주세요.")
        else:
            chosen = region_share.set_index("지역").loc[picked].reset_index()
            st.plotly_chart(create_region_zone_columns(chosen, top_n=5, height=250), config=PLOTLY_CONFIG, key="fp_compare")
            st.dataframe(
                chosen[["지역", "전체면적(ha)", "면적비중(%)", "산림유전자원 보호구역(ha)", "유전자원비중(%)"]],
                width="stretch", hide_index=True,
                column_config={
                    "전체면적(ha)": st.column_config.NumberColumn(format="localized"),
                    "산림유전자원 보호구역(ha)": st.column_config.NumberColumn("유전자원(ha)", format="localized"),
                    "면적비중(%)": st.column_config.NumberColumn(format="%.1f%%"),
                    "유전자원비중(%)": st.column_config.NumberColumn(format="%.1f%%"),
                },
            )
    with m1, card("tiles", "시도 격자 지도", "mountain"):
        metrics = {"전체 면적": "전체면적(ha)", "유전자원 면적": "산림유전자원 보호구역(ha)", "유전자원 비중": "유전자원비중(%)"}
        metric_label = st.radio("지도 색상 지표", list(metrics), horizontal=True, key="fp_metric",
                                label_visibility="collapsed")
        st.plotly_chart(
            create_region_tile_map(region_share, height=390, metric=metrics[metric_label], selected=picked),
            config=PLOTLY_CONFIG, key="fp_tiles",
        )
        note(f"진할수록 {metric_label} 값이 큽니다. 위치를 단순화한 격자 지도이며 실제 경계가 아닙니다.")

    with card("q3", "지역별 순위 · 산림유전자원보호구역 통계", "shield"):
        f1, f2 = st.columns([3, 3], vertical_alignment="bottom")
        region_scope = f1.selectbox(
            "관할 구분", list(REGION_SCOPE_LABELS), format_func=lambda v: REGION_SCOPE_LABELS[v],
            key="region_scope_select",
        )
        sort_by = f2.radio("정렬 기준", ["유전자원 비중순", "총면적순"], horizontal=True, key="q3_sort_radio")
        q3_df = get_q3_forest_zones(forest_df, scope=region_scope, sort_by=sort_by)
        q3_left, q3_right = st.columns([5, 7], gap="medium")
        with q3_left:
            note(f"상위 {min(8, len(q3_df))}개 지역 유형별 면적 (ha · 괄호는 유전자원 비중과 전체 면적)")
            st.plotly_chart(create_q3_stacked_bar_chart(q3_df, top_n=8), config=PLOTLY_CONFIG, key="q3_stacked_bar")
        with q3_right:
            note(f"순위표 {len(q3_df)}개 권역 · {sort_by} · '◀ 연계'는 {selected_park} 관할")
            st.dataframe(
                _style_q3_table(q3_df, linked_regions), width="stretch", height=360, hide_index=True, key="q3_table"
            )
        f_note, f_dl = st.columns([3.2, 1.2], gap="medium", vertical_alignment="center")
        with f_note:
            note("대구(7 ha)·인천·대전(8 ha) 등 극소 면적 지역은 비중이 100%여도 절대 면적이 작으므로 면적과 함께 해석하세요.")
        with f_dl:
            csv_button(f"비교표 CSV ({len(q3_df)}행)", q3_df[Q3_DISPLAY_COLUMNS],
                       "산림보호구역_유형비교_사전진단.csv", "download_q3_csv", type="primary", width="stretch")


# ---------------------------------------------------------------------------
# 4. 공간 진단
# ---------------------------------------------------------------------------
def _render_spatial_page(bio_df: pd.DataFrame, forest_df: pd.DataFrame, park_options: list[str]) -> None:
    render_header(
        "공간 진단",
        "기준 좌표와 분석 반경을 지정해 주변의 생물자원 출현 기록을 확인합니다.",
        [f"조사 {_survey_period(bio_df)}", "참고용 사전 진단 · 법정 보호종 등급 미연계"],
    )
    selected_park = _park_toolbar("spatial", park_options, bio_df, forest_df)
    n_exotic = int(exotic_mask(bio_df.loc[bio_df["국립공원"] == selected_park]).sum())
    exclude = _exotic_toggle("spatial", n_exotic)
    bio_view = apply_exotic_filter(bio_df, exclude)
    kpi = get_park_kpi(bio_view, forest_df, selected_park)

    park_df = bio_view.loc[bio_view["국립공원"] == selected_park]
    # 기준 지점 목록은 토글과 무관하게 전체 데이터로 만든다 (선택값이 바뀌지 않도록).
    presets = get_park_coordinate_presets(bio_df, selected_park)
    if not presets:
        st.info(
            f"'{selected_park}'은(는) 유효한 위·경도 조사 좌표와 기본 기준 지점이 없어 "
            "공간 반경 진단을 수행할 수 없습니다."
        )
        return

    # 기준 좌표 상태: 공원이 바뀌면 첫 프리셋 좌표로 초기화한다.
    # 다른 화면을 다녀오면 위젯 상태가 지워지므로 별도 보관한 좌표로 복원한다.
    if st.session_state.get("sp_park") != selected_park:
        st.session_state["sp_park"] = selected_park
        st.session_state["sp_lat"] = float(presets[0]["lat"])
        st.session_state["sp_lon"] = float(presets[0]["lon"])
        st.session_state["sp_paste"] = ""
        st.session_state.pop("sp_paste_error", None)
    elif "sp_lat" not in st.session_state:
        st.session_state["sp_lat"], st.session_state["sp_lon"] = st.session_state["sp_center"]

    def _apply_preset() -> None:
        chosen = next(p for p in presets if p["label"] == st.session_state[f"sp_preset_{selected_park}"])
        st.session_state["sp_lat"] = float(chosen["lat"])
        st.session_state["sp_lon"] = float(chosen["lon"])

    def _apply_paste() -> None:
        parsed = parse_coordinate_text(st.session_state.get("sp_paste", ""))
        if isinstance(parsed, str):
            st.session_state["sp_paste_error"] = parsed
        else:
            st.session_state["sp_lat"], st.session_state["sp_lon"] = parsed
            st.session_state.pop("sp_paste_error", None)

    def _zoom(step: int) -> None:
        current = st.session_state.get("sp_zoom", 0)
        st.session_state["sp_zoom"] = 0 if step == 0 else max(-4, min(4, current + step))

    with st.container(key="grid_spatial"):
        left_col, map_col, right_col = st.columns([2.9, 5.6, 3.7], gap="small")

    with left_col, card("sp_input", "좌표 · 반경 설정", "pin"):
        st.selectbox(
            "기준 지점 선택", [p["label"] for p in presets],
            key=f"sp_preset_{selected_park}", on_change=_apply_preset,
        )
        c_lat, c_lon = st.columns(2, gap="small")
        center_lat = c_lat.number_input("위도", key="sp_lat", format="%.5f", step=0.001, min_value=32.5, max_value=39.5)
        center_lon = c_lon.number_input("경도", key="sp_lon", format="%.5f", step=0.001, min_value=123.5, max_value=132.5)
        st.session_state["sp_center"] = (center_lat, center_lon)
        st.text_input(
            "좌표 붙여넣기 (위도, 경도)", key="sp_paste", placeholder="예: 36.5399, 127.8369", on_change=_apply_paste,
            help="좌표를 붙여넣고 Enter를 누르면 기준 좌표가 이동합니다. '경도, 위도' 순서도 자동으로 바로잡습니다.",
        )
        if st.session_state.get("sp_paste_error"):
            st.error(st.session_state["sp_paste_error"], icon=":material/error:")
        radius_meters = {"500 m": 500, "1.0 km": 1000, "3.0 km": 3000}
        radius_label = st.radio(
            "분석 반경 (환경영향평가 동·식물상 영향권 기준 사전 스크리닝)", list(radius_meters), index=1,
            key="radius_radio", format_func=lambda v: f"{v} · {RADIUS_CONTEXT[radius_meters[v]]['zone']}",
            help=RADIUS_DISCLAIMER,
        )
        radius_m = radius_meters[radius_label]
        ctx = RADIUS_CONTEXT[radius_m]
        st.markdown(
            f"<div class='radius-note'><b>{html.escape(ctx['zone'])} · {html.escape(ctx['short'])}</b>"
            f"<span>{html.escape(ctx['detail'])}</span><em>법정 개발 금지 거리가 아닌 사전 스크리닝 범위입니다.</em></div>",
            unsafe_allow_html=True,
        )
        taxon_filter = st.selectbox(
            "생물분류 필터", ["전체", "관속식물류", "포유류", "조류·파충류", "미분류(외래꽃사슴)"],
            key="taxon_filter_select",
        )
        st.markdown("<p class='sub-title'>추가 지점 관리</p>", unsafe_allow_html=True)
        note("행을 추가해 이름·위도·경도를 입력하면 지도에 보라색으로 표시됩니다. 행을 선택해 삭제할 수 있습니다.")
        edited = st.data_editor(
            pd.DataFrame({"이름": pd.Series(dtype="str"), "위도": pd.Series(dtype="float"),
                          "경도": pd.Series(dtype="float")}),
            key="sp_points_editor", num_rows="dynamic", hide_index=True, width="stretch",
            column_config={
                "위도": st.column_config.NumberColumn(format="%.5f", min_value=32.5, max_value=39.5),
                "경도": st.column_config.NumberColumn(format="%.5f", min_value=123.5, max_value=132.5),
            },
        )

    extra_points = build_extra_points(edited, center_lat, center_lon, radius_m)
    in_radius_df = filter_by_radius_and_taxon(
        bio_df=bio_view, park_name=selected_park, center_lat=center_lat, center_lon=center_lon,
        radius_m=radius_m, taxon_filter=taxon_filter,
    )
    verdict = evaluate_pre_verdict(in_radius_df)
    _, q2_meta = get_q2_monthly_trend(bio_view, selected_park)
    highlight_df = None

    # 결과 패널을 먼저 계산해야 목록에서 고른 종을 지도에 바로 강조할 수 있다.
    with right_col, card("sp_verdict", "법령 기반 사전 검토 4단계", "shield"):
        # Step 1. 법정 구역 저촉 여부
        st.markdown(
            "<div class='step-head'><i>1</i>법정 구역 저촉 여부 <small>자연공원법·산림보호법·산지관리법</small></div>"
            "<span class='verdict-badge-info'>판단 보류 · 별도 확인 필요</span>"
            "<div class='wide-row' style='margin-top:8px'>"
            f"<div><span>{html.escape(kpi['local_region'])} (시도)</span><b>{kpi['local_total_ha']:,} ha</b>"
            f"<em>산림유전자원보호구역 {kpi['local_genetic_pct']:.1f}%</em></div>"
            f"<div><span>{html.escape(kpi['agency_region'])} (지방청)</span><b>{kpi['agency_total_ha']:,} ha</b>"
            f"<em>산림유전자원보호구역 {kpi['agency_genetic_pct']:.1f}%</em></div></div>",
            unsafe_allow_html=True,
        )
        note("관할 권역의 산림보호구역 지정 면적(참고)입니다. 경계 폴리곤·국립공원 용도지구 데이터가 없어 기준 좌표의 "
             "구역 편입 여부는 판단하지 않습니다. 산지정보시스템·공원용도지구도로 별도 확인이 필요합니다.")

        # Step 2. 영향권 생물자원 스크리닝
        st.markdown(
            f"<div class='step-head'><i>2</i>영향권 생물자원 스크리닝 <small>환경영향평가법 · {html.escape(radius_label_text(radius_m))}</small></div>"
            f"<span class='verdict-badge-{verdict['variant']}'>1차 판정 · {html.escape(verdict['full_label'])}</span>",
            unsafe_allow_html=True,
        )
        note(verdict["reason"] + f" ({exotic_basis_label(exclude)})")
        taxa = in_radius_df["생물분류"].value_counts() if not in_radius_df.empty else pd.Series(dtype=int)
        taxa_html = " · ".join(f"{html.escape(str(t))} {int(c):,}건" for t, c in taxa.items()) or "출현 기록 없음"
        st.markdown(
            f"<div class='stat-row'><div><b>{verdict['records']:,}</b><span>조사 기록(건)</span></div>"
            f"<div><b>{verdict['species']:,}</b><span>발견 생물종</span></div>"
            f"<div><b>{verdict['individuals']:,}</b><span>누적 개체수</span></div></div>"
            f"<p class='muted-note' style='margin-top:6px'>분류군 분포: {taxa_html}</p>",
            unsafe_allow_html=True,
        )
        with st.expander("법령·판정 기준 안내", icon=":material/gavel:"):
            st.markdown("**법령과의 관계**\n" + "\n".join(f"- {html.escape(t)}" for t in legal_basis_lines()))
            st.markdown("**1차 판정 규칙 (코드 적용값)**\n" + "\n".join(f"- {html.escape(t)}" for t in verdict_rule_lines()))
            st.markdown("**영향권 반경의 의미**\n" + "\n".join(
                f"- {html.escape(radius_label_text(r))}: {html.escape(c['detail'])}" for r, c in RADIUS_CONTEXT.items()
            ))

        # Step 3. 필수 법령 검토 체크리스트
        st.markdown("<div class='step-head'><i>3</i>필수 법령 검토 체크리스트 <small>자동 생성</small></div>",
                    unsafe_allow_html=True)
        st.markdown(
            "<ul class='law-list'>" + "".join(
                f"<li><b>[{html.escape(law)}]</b> {html.escape(item)}<span>{html.escape(state)}</span></li>"
                for law, item, state in build_legal_checklist(in_radius_df, radius_m)
            ) + "</ul>",
            unsafe_allow_html=True,
        )

        # Step 4. 사전 협의 기초 요약 문안
        st.markdown("<div class='step-head'><i>4</i>사전 협의 기초 요약 문안</div>", unsafe_allow_html=True)
        st.code(build_review_summary(kpi, q2_meta, in_radius_df=in_radius_df, radius_m=radius_m,
                                     exclude_exotic=exclude, exotic_count=n_exotic, verdict=verdict),
                language=None, wrap_lines=True, height=200)
        note("우측 상단 아이콘으로 복사할 수 있습니다.")

        st.markdown("<p class='sub-title' style='margin-top:6px'>반경 내 상세 자료</p>", unsafe_allow_html=True)
        tab_species, tab_data, tab_zone = st.tabs(["생물종", "조사 데이터", "보호구역 유형"])
        empty_message = "선택한 반경·분류 조건에 조사 기록이 없습니다. 반경을 넓히거나 기준 지점을 바꿔 보세요."
        with tab_species:
            if in_radius_df.empty:
                st.info(empty_message)
            else:
                species = (
                    in_radius_df.groupby(["분류명", "생물분류"], as_index=False)
                    .agg(건수=("분류명", "size"), 개체수=("개체수", "sum"), 최근접=("거리(m)", "min"))
                    .sort_values("최근접").reset_index(drop=True)
                )
                note("행을 선택하면 지도에서 해당 종의 위치가 진한 테두리로 표시됩니다.")
                event = st.dataframe(
                    species, width="stretch", height=260, hide_index=True,
                    on_select="rerun", selection_mode="single-row",
                    key=f"sp_species_{selected_park}_{center_lat}_{center_lon}_{radius_m}_{taxon_filter}",
                    column_config={
                        "최근접": st.column_config.NumberColumn("최근접(m)", format="%.0f"),
                        "개체수": st.column_config.NumberColumn(format="localized"),
                    },
                )
                if event.selection.rows:
                    chosen = species.iloc[event.selection.rows[0]]["분류명"]
                    highlight_df = in_radius_df.loc[in_radius_df["분류명"] == chosen]
        with tab_data:
            if in_radius_df.empty:
                st.info(empty_message)
            else:
                data_cols = ["분류명", "생물분류", "개체수", "거리(m)", "조사일자", "조사위치"]
                st.dataframe(in_radius_df[data_cols], width="stretch", height=260, hide_index=True,
                             column_config={"거리(m)": st.column_config.NumberColumn(format="%.1f")})
                csv_button(f"반경 내 기록 CSV ({len(in_radius_df):,}건)", in_radius_df[data_cols + ["위도", "경도"]],
                           f"{selected_park}_반경{radius_m}m_조사기록.csv", "download_radius_csv", width="stretch")
        with tab_zone:
            local_row = forest_df.loc[forest_df["지역"] == kpi["local_region"]]
            agency_row = forest_df.loc[forest_df["지역"] == kpi["agency_region"]]
            compare_df = pd.DataFrame([
                {
                    "보호구역 유형": zt.replace("(ha)", ""),
                    f"{kpi['local_region']}(ha)": int(local_row[zt].iloc[0]) if not local_row.empty else 0,
                    f"{kpi['agency_region']}(ha)": int(agency_row[zt].iloc[0]) if not agency_row.empty else 0,
                }
                for zt in ZONE_COLUMNS
            ])
            st.dataframe(compare_df.style.format({c: "{:,}" for c in compare_df.columns[1:]}),
                         width="stretch", hide_index=True)
            note("관할 시도·지방청의 유형별 지정 면적입니다. 기준 좌표의 구역 편입 여부는 Step 1처럼 별도 확인이 필요합니다.")

    with map_col, card("sp_map", "생물자원 출현 지도", "mountain"):
        with st.container(horizontal=True):
            st.button("확대", icon=":material/zoom_in:", key="zoom_in", on_click=_zoom, args=(1,))
            st.button("축소", icon=":material/zoom_out:", key="zoom_out", on_click=_zoom, args=(-1,))
            st.button("반경에 맞춤", icon=":material/center_focus_strong:", key="zoom_fit", on_click=_zoom, args=(0,))
        st.pydeck_chart(
            create_spatial_deck(park_df, in_radius_df, center_lat, center_lon, radius_m, extra_points,
                                highlight_df=highlight_df, zoom_step=st.session_state.get("sp_zoom", 0)),
            height=620, key="spatial_deck",
        )
        legend = [(SPATIAL_PIN_COLOR, "기준 좌표"), ("#F0A859", f"분석 반경 {radius_label_text(radius_m)}")]
        if not in_radius_df.empty:
            legend += [(TAXON_COLORS.get(t, "#238253"), f"반경 내 {t}") for t in in_radius_df["생물분류"].unique()]
        legend += [("#787D7B", "반경 밖 기록"), (SPATIAL_POINT_COLOR, "추가 지점")]
        st.markdown(
            "<div class='map-legend'>"
            + "".join(f"<span><i style='background:{c}'></i>{html.escape(t)}</span>" for c, t in legend)
            + "</div>",
            unsafe_allow_html=True,
        )
        inside = int(extra_points["반경내"].sum()) if not extra_points.empty else 0
        extra_note = f" · 추가 지점 {len(extra_points)}개 중 {inside}개 반경 안" if not extra_points.empty else ""
        note(f"기준 좌표 {center_lat:.5f}, {center_lon:.5f}{extra_note} · 마우스 휠로도 확대·축소할 수 있고, "
             "마커에 올리면 상세 정보가 보입니다.")


# ---------------------------------------------------------------------------
# 5. 데이터 출처
# ---------------------------------------------------------------------------
def _source_table(rows: list[tuple[str, str]]) -> None:
    body = "".join(f"<tr><th>{html.escape(k)}</th><td>{html.escape(v)}</td></tr>" for k, v in rows)
    st.markdown(f"<table class='src-table'>{body}</table>", unsafe_allow_html=True)


def _render_source_page(bio_df: pd.DataFrame, forest_df: pd.DataFrame) -> None:
    render_header(
        "데이터 출처",
        "대시보드에 사용한 공공데이터의 범위, 정제 기준, 해석 시 유의사항입니다.",
        [f"생물자원 {_survey_period(bio_df)}", f"보호구역 기준일 {FOREST_DATE}"],
    )
    with st.container(key="grid_src"):
        s1, s2 = st.columns(2, gap="small")
    with s1, card("src_bio", "국립공원 생물자원 현황 (2024)", "paw"):
        _source_table([
            ("제공 기관", "국립공원공단"),
            ("조사 기간", _survey_period(bio_df)),
            ("데이터 건수", f"{len(bio_df):,}건 · 고유 생물종 {bio_df['분류명'].nunique():,}종 · "
                       f"{int(bio_df['개체수'].sum()):,}개체"),
            ("대상 공원", ", ".join(bio_df["국립공원"].value_counts().index)),
            ("원본 파일", DEFAULT_BIO_PATH.name),
            ("정제 기준", "생물분류 결측은 '미분류(분류명)'으로 보정, 조사위치 결측은 조사주소로 대체, "
                      "Excel 일련번호는 날짜로 변환, 개체수 결측은 0"),
            ("외래종 구분", "생물분류가 비어 '미분류(외래꽃사슴)'으로 보정된 130건(속리산)은 보전 대상종이 아닌 관리 대상 "
                         "외래종입니다. 대시보드·생물자원·공간 진단 화면의 '외래종 제외' 토글로 뺄 수 있으며, 기본값은 전체 포함입니다."),
            ("유의사항", "일부 국립공원만 수록되어 있고 공원·월별 조사 횟수가 다릅니다. 법정 보호종 등급 정보는 없습니다."),
        ])
        st.download_button("원본 파일 받기", DEFAULT_BIO_PATH.read_bytes(), DEFAULT_BIO_PATH.name,
                           key="dl_bio_raw", icon=":material/download:", width="stretch")
        csv_button("정제 데이터 CSV", bio_df[RECORD_COLUMNS], "국립공원_생물자원_정제.csv", "dl_bio_clean",
                   type="primary", width="stretch")
    with s2, card("src_forest", "산림청 산림보호구역 지정현황", "shield"):
        _source_table([
            ("제공 기관", "산림청"),
            ("기준일", f"{FOREST_DATE} 지정 현황"),
            ("데이터 건수", f"{len(forest_df)}개 권역 (지방산림청 5 + 시도 17) · "
                       f"{int(forest_df['전체면적(ha)'].sum()):,} ha"),
            ("보호구역 유형", "산림유전자원, 수원함양(1·2·3종), 경관, 재해방지, 생활환경"),
            ("원본 파일", DEFAULT_FOREST_ZONE_PATH.name),
            ("정제 기준", "면적 결측은 0으로 치환, 컬럼명·지역명 공백 정규화, 전체면적은 7개 유형의 합"),
            ("유의사항", "구역 경계(좌표) 정보가 없습니다. 시도 비중은 17개 시도 면적 합계 대비이며, "
                      "극소 면적 지역은 비중과 면적을 함께 해석해야 합니다."),
        ])
        st.download_button("원본 파일 받기", DEFAULT_FOREST_ZONE_PATH.read_bytes(), DEFAULT_FOREST_ZONE_PATH.name,
                           key="dl_forest_raw", icon=":material/download:", width="stretch")
        csv_button("정제 데이터 CSV", forest_df, "산림보호구역_정제.csv", "dl_forest_clean",
                   type="primary", width="stretch")
    insight_panel("notes", "해석 시 유의사항", [
        ("두 데이터의 시점이 다릅니다", f"생물자원은 2024년, 산림보호구역은 {FOREST_DATE} 기준입니다."),
        ("공원과 보호구역의 연결", "공원별 관할 시도·지방산림청을 대표 권역으로 연결한 것이며, 공원 경계와 일치하지 않습니다."),
        ("법령 검토와의 관계", legal_basis_lines()[0]),
        ("분석 반경의 의미", legal_basis_lines()[1]),
        ("공간 진단의 1차 판정", "영향권 반경 내 출현 기록만으로 판정합니다. " + " / ".join(verdict_rule_lines()[:3])
                           + ". 관할 권역 보호구역 면적은 판정에 반영하지 않는 참고 지표이며, AI 모델이 아닌 규칙형 참고 진단으로 "
                             "인허가 판단을 대신하지 않습니다."),
    ], tag="안내")


# ---------------------------------------------------------------------------
def main() -> None:
    """애플리케이션 메인 진입점."""
    st.markdown(global_css(), unsafe_allow_html=True)
    page = render_sidebar()

    try:
        bio_df = load_bio_data()
        forest_df = load_forest_zone_data()
    except DataLoadError as exc:
        st.error(f"데이터 로드 실패: {exc}")
        st.stop()

    park_options = bio_df["국립공원"].value_counts().index.tolist()
    st.session_state.setdefault("active_park", park_options[0])

    if page == "국립공원 생물자원":
        _render_bio_page(bio_df, forest_df, park_options)
    elif page == "산림보호구역":
        _render_forest_page(bio_df, forest_df, park_options)
    elif page == "공간 진단":
        _render_spatial_page(bio_df, forest_df, park_options)
    elif page == "데이터 출처":
        _render_source_page(bio_df, forest_df)
    else:
        _render_overview(bio_df, forest_df, park_options)


if __name__ == "__main__":
    main()
