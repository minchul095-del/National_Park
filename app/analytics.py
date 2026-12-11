"""핵심 분석(Q1~Q3), Haversine 반경 계산, 1차 판정 및 협의 요약 생성 모듈."""

from __future__ import annotations

import math
from typing import Any

import pandas as pd

from app.data_loader import get_linked_regions

# Tab 2 공원별 기본 기준 좌표 프리셋 (위도, 경도, 지점명)
DEFAULT_PARK_COORDS: dict[str, dict[str, Any]] = {
    "속리산": {"lat": 36.5399, "lon": 127.8369, "label": "상수원지 인근"},
    "오대산": {"lat": 37.7660, "lon": 128.5771, "label": "진부면 동산리 일원"},
    "변산반도": {"lat": 35.6313, "lon": 126.5835, "label": "중계리 일원"},
}


def haversine_meters(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    """두 WGS84 좌표 간 대원 거리(m)를 Haversine 공식으로 계산한다."""
    radius_m = 6_371_000.0
    phi1, phi2 = math.radians(lat1), math.radians(lat2)
    d_phi = math.radians(lat2 - lat1)
    d_lambda = math.radians(lon2 - lon1)

    a = (
        math.sin(d_phi / 2.0) ** 2
        + math.cos(phi1) * math.cos(phi2) * math.sin(d_lambda / 2.0) ** 2
    )
    return 2.0 * radius_m * math.atan2(math.sqrt(a), math.sqrt(1.0 - a))


def get_park_kpi(
    bio_df: pd.DataFrame,
    forest_df: pd.DataFrame,
    park_name: str,
) -> dict[str, Any]:
    """선택된 국립공원 및 연계 권역의 상단 4대 KPI 지표를 산출한다."""
    park_df = bio_df.loc[bio_df["국립공원"] == park_name]
    linked = get_linked_regions(park_name, bio_df)

    unique_species = int(park_df["분류명"].nunique()) if not park_df.empty else 0
    # 생물분류 결측 보정분('미분류(...)')에 해당하는 종 수 (예: 속리산 외래꽃사슴 1종)
    unclassified_species = (
        int(park_df.loc[park_df["생물분류"].str.startswith("미분류"), "분류명"].nunique())
        if not park_df.empty
        else 0
    )
    record_count = int(len(park_df))
    total_individuals = int(park_df["개체수"].sum()) if not park_df.empty else 0

    if not park_df.empty:
        top_taxon = str(park_df["생물분류"].value_counts().idxmax())
        top_taxon_count = int(park_df["생물분류"].value_counts().max())
        top_taxon_pct = round((top_taxon_count / record_count) * 100, 1)
    else:
        top_taxon = "없음"
        top_taxon_pct = 0.0

    local_row = forest_df.loc[forest_df["지역"] == linked["local"]]
    agency_row = forest_df.loc[forest_df["지역"] == linked["agency"]]

    local_total_ha = int(local_row["전체면적(ha)"].iloc[0]) if not local_row.empty else 0
    local_genetic_ha = (
        int(local_row["산림유전자원 보호구역(ha)"].iloc[0]) if not local_row.empty else 0
    )
    local_genetic_pct = float(local_row["유전자원비중(%)"].iloc[0]) if not local_row.empty else 0.0

    agency_total_ha = int(agency_row["전체면적(ha)"].iloc[0]) if not agency_row.empty else 0
    agency_genetic_ha = (
        int(agency_row["산림유전자원 보호구역(ha)"].iloc[0]) if not agency_row.empty else 0
    )
    agency_genetic_pct = (
        float(agency_row["유전자원비중(%)"].iloc[0]) if not agency_row.empty else 0.0
    )

    return {
        "park_name": park_name,
        "local_region": linked["local"],
        "agency_region": linked["agency"],
        "unique_species": unique_species,
        "unclassified_species": unclassified_species,
        "record_count": record_count,
        "total_individuals": total_individuals,
        "top_taxon": top_taxon,
        "top_taxon_pct": top_taxon_pct,
        "local_total_ha": local_total_ha,
        "local_genetic_ha": local_genetic_ha,
        "local_genetic_pct": local_genetic_pct,
        "agency_total_ha": agency_total_ha,
        "agency_genetic_ha": agency_genetic_ha,
        "agency_genetic_pct": agency_genetic_pct,
    }


def get_q1_park_comparison(
    bio_df: pd.DataFrame,
    sort_by: str = "고유 종수",
) -> pd.DataFrame:
    """Q1: 국립공원별 고유 종수, 조사 건수, 총 개체수 비교 테이블을 산출한다."""
    grouped = (
        bio_df.groupby("국립공원", as_index=False)
        .agg(
            고유종수=("분류명", "nunique"),
            조사건수=("분류명", "count"),
            총개체수=("개체수", "sum"),
        )
    )
    grouped = grouped.rename(
        columns={
            "고유종수": "고유 종수",
            "조사건수": "조사 건수",
            "총개체수": "총 개체수",
        }
    )
    sort_col = sort_by if sort_by in ("총 개체수", "조사 건수") else "고유 종수"
    return grouped.sort_values(by=[sort_col, "조사 건수"], ascending=[False, False]).reset_index(
        drop=True
    )


def get_q2_taxonomic_distribution(bio_df: pd.DataFrame, park_name: str) -> pd.DataFrame:
    """Q2-1: 선택 국립공원의 생물분류별 조사 건수 및 비중(%)을 계산한다."""
    park_df = bio_df.loc[bio_df["국립공원"] == park_name]
    if park_df.empty:
        return pd.DataFrame(columns=["생물분류", "조사건수", "비중(%)", "개체수합계"])

    grouped = (
        park_df.groupby("생물분류", as_index=False)
        .agg(
            조사건수=("분류명", "count"),
            개체수합계=("개체수", "sum"),
        )
        .sort_values(by="조사건수", ascending=False)
        .reset_index(drop=True)
    )
    total = int(grouped["조사건수"].sum())
    grouped["비중(%)"] = (grouped["조사건수"] / total * 100).round(1) if total > 0 else 0.0
    return grouped


def get_q2_monthly_trend(
    bio_df: pd.DataFrame,
    park_name: str,
) -> tuple[pd.DataFrame, dict[str, Any]]:
    """Q2-2: 선택 국립공원의 2024년 1~11월 월별 조사 추이 및 정점 월 정보를 반환한다."""
    park_df = bio_df.loc[bio_df["국립공원"] == park_name]
    months = pd.DataFrame({"조사월": list(range(1, 12))})

    if park_df.empty:
        months["조사건수"] = 0
        months["개체수합계"] = 0
    else:
        agg = (
            park_df.groupby("조사월", as_index=False)
            .agg(
                조사건수=("분류명", "count"),
                개체수합계=("개체수", "sum"),
            )
        )
        months = months.merge(agg, on="조사월", how="left").fillna(0)
        months["조사건수"] = months["조사건수"].astype(int)
        months["개체수합계"] = months["개체수합계"].astype(int)

    months["월라벨"] = months["조사월"].apply(lambda m: f"{m}월")
    peak_idx = int(months["조사건수"].idxmax())
    peak_month = int(months.loc[peak_idx, "조사월"])
    peak_count = int(months.loc[peak_idx, "조사건수"])

    taxon_df = get_q2_taxonomic_distribution(bio_df, park_name)
    if not taxon_df.empty:
        top_tax = taxon_df.iloc[0]
        insight = (
            f"{park_name}은 {peak_month}월({peak_count}건)에 조사가 가장 집중되었으며, "
            f"분류군 중 '{top_tax['생물분류']}'({int(top_tax['조사건수'])}건, {top_tax['비중(%)']}%) 비중이 가장 높습니다."
        )
    else:
        insight = f"{park_name}의 조사 데이터가 없습니다."

    meta = {
        "peak_month": peak_month,
        "peak_count": peak_count,
        "peak_label": f"{peak_month}월 {peak_count}건 정점",
        "insight": insight,
    }
    return months, meta


def get_q3_forest_zones(
    forest_df: pd.DataFrame,
    scope: str = "전체",
    sort_by: str = "유전자원 비중순",
) -> pd.DataFrame:
    """Q3: 관할 구분 필터 및 정렬 기준에 따른 산림보호구역 비교 데이터를 반환한다."""
    filtered = forest_df.copy()
    if scope == "공사유림·타부처국유림(시도별)":
        filtered = filtered.loc[filtered["분류"] != "산림청소관국유림"]
    elif scope == "산림청소관국유림(지방청별)":
        filtered = filtered.loc[filtered["분류"] == "산림청소관국유림"]

    if sort_by == "총면적순":
        filtered = filtered.sort_values(
            by=["전체면적(ha)", "산림유전자원 보호구역(ha)"],
            ascending=[False, False],
        )
    else:
        filtered = filtered.sort_values(
            by=["유전자원비중(%)", "산림유전자원 보호구역(ha)", "전체면적(ha)"],
            ascending=[False, False, False],
        )

    return filtered.reset_index(drop=True)


def get_park_coordinate_presets(bio_df: pd.DataFrame, park_name: str) -> list[dict[str, Any]]:
    """Tab 2 공간 인스펙터용 기준 좌표 프리셋 목록을 반환한다."""
    presets: list[dict[str, Any]] = []
    if park_name in DEFAULT_PARK_COORDS:
        base = DEFAULT_PARK_COORDS[park_name]
        presets.append(
            {
                "label": f"[기본] {base['label']}",
                "lat": float(base["lat"]),
                "lon": float(base["lon"]),
            }
        )

    park_df = bio_df.loc[bio_df["국립공원"] == park_name].dropna(subset=["위도", "경도"])
    if not park_df.empty:
        mean_lat = round(float(park_df["위도"].mean()), 4)
        mean_lon = round(float(park_df["경도"].mean()), 4)
        presets.append(
            {
                "label": f"{park_name} 전체 조사 평균 중심",
                "lat": mean_lat,
                "lon": mean_lon,
            }
        )

        top_sites = (
            park_df.groupby("조사위치", as_index=False)
            .agg(건수=("분류명", "count"), 위도=("위도", "first"), 경도=("경도", "first"))
            .sort_values(by="건수", ascending=False)
            .head(5)
        )
        for _, row in top_sites.iterrows():
            presets.append(
                {
                    "label": f"{row['조사위치']} ({int(row['건수'])}건)",
                    "lat": round(float(row["위도"]), 4),
                    "lon": round(float(row["경도"]), 4),
                }
            )

    return presets


def filter_by_radius_and_taxon(
    bio_df: pd.DataFrame,
    park_name: str,
    center_lat: float,
    center_lon: float,
    radius_m: int,
    taxon_filter: str = "전체",
) -> pd.DataFrame:
    """기준 좌표와 반경(m), 생물분류 필터를 적용한 공간 조회 결과를 반환한다."""
    subset = bio_df.loc[bio_df["국립공원"] == park_name].dropna(subset=["위도", "경도"]).copy()
    if subset.empty:
        subset["거리(m)"] = pd.Series(dtype=float)
        return subset

    if taxon_filter != "전체":
        if taxon_filter == "조류·파충류":
            subset = subset.loc[subset["생물분류"].isin(["조류", "파충류"])]
        else:
            subset = subset.loc[subset["생물분류"] == taxon_filter]

    if subset.empty:
        subset["거리(m)"] = pd.Series(dtype=float)
        return subset

    subset["거리(m)"] = subset.apply(
        lambda row: round(
            haversine_meters(center_lat, center_lon, float(row["위도"]), float(row["경도"])),
            1,
        ),
        axis=1,
    )
    in_radius = subset.loc[subset["거리(m)"] <= float(radius_m)].sort_values(
        by=["거리(m)", "개체수"], ascending=[True, False]
    )
    return in_radius.reset_index(drop=True)


# ---------------------------------------------------------------------------
# 외래종(생물분류 결측 → '미분류(...)' 보정분, 현 데이터는 속리산 외래꽃사슴 130건) 분리
# ---------------------------------------------------------------------------
EXOTIC_LABEL = "외래종(외래꽃사슴·미분류)"


def exotic_mask(df: pd.DataFrame) -> pd.Series:
    """생물분류가 '미분류'로 보정된 기록(관리 대상 외래종) 여부."""
    return df["생물분류"].astype(str).str.startswith("미분류")


def apply_exotic_filter(df: pd.DataFrame, exclude: bool) -> pd.DataFrame:
    """exclude=True이면 미분류(외래종) 기록을 뺀다. 기본(False)은 전체 그대로."""
    return df.loc[~exotic_mask(df)] if exclude else df


def exotic_basis_label(exclude: bool) -> str:
    return "외래종 제외 기준" if exclude else "전체 포함 기준"


# ---------------------------------------------------------------------------
# 공간 진단: 영향권 반경의 의미 (법정 이격거리가 아님)
# ---------------------------------------------------------------------------
RADIUS_CONTEXT: dict[int, dict[str, str]] = {
    500: {
        "zone": "직접 영향권",
        "short": "식물상·식생 집중 검토",
        "detail": "사업 부지와 맞닿은 범위로, 식물상·식생 훼손을 집중 검토합니다. 인근에 지정 문화유산·자연유산이 있으면 "
                  "역사문화환경 보존지역(문화유산법상 외곽경계 500m 안에서 시·도 조례로 정함) 해당 여부도 함께 확인합니다.",
    },
    1000: {
        "zone": "일반 영향권",
        "short": "포유류 등 육상동물 행동권 검토",
        "detail": "포유류 등 육상동물의 행동권을 고려해 서식지와 이동 경로에 미치는 영향을 검토합니다.",
    },
    3000: {
        "zone": "광역 영향권",
        "short": "조류·대형 포유류 행동권 및 광역 파급 검토",
        "detail": "조류·대형 포유류의 넓은 행동권과 광역 생태 파급을 검토합니다.",
    },
}
RADIUS_DISCLAIMER = (
    "이 반경은 법령이 정한 개발 금지 거리가 아니라, 환경영향평가 동·식물상 현황조사의 영향권 구분을 참고해 "
    "이 서비스가 정한 사전 스크리닝 범위입니다. 실제 조사 범위는 평가서 작성 시 사업 특성에 따라 정합니다."
)


def radius_label_text(radius_m: int) -> str:
    """'1.0 km · 일반 영향권' 형태 라벨."""
    dist = f"{radius_m} m" if radius_m < 1000 else f"{radius_m / 1000:.1f} km"
    return f"{dist} · {RADIUS_CONTEXT[radius_m]['zone']}"


# ---------------------------------------------------------------------------
# 공간 진단 1차 판정 — 영향권(반경) 내 출현 기록만으로 판정한다.
# 관할 권역 보호구역 면적은 판정에 쓰지 않고 Step 1 참고 지표로만 보여준다.
# 판정은 개발 가부가 아니라 '다음에 필요한 행정 검토 단계'를 안내한다.
# ---------------------------------------------------------------------------
LOCAL_LIMIT_RECORDS = 10       # 반경 내 조사 건수
LOCAL_LIMIT_SPECIES = 10       # 반경 내 고유 종수(분류명)
LOCAL_LIMIT_INDIVIDUALS = 1000  # 반경 내 개체수 합계

VERDICT_LEVELS: dict[str, tuple[str, str]] = {
    "error": ("중점 검토", "정밀 생태조사·관계기관 사전협의 필요"),
    "warning": ("조건부 검토", "정밀 생태조사·사전협의 권장"),
    "info": ("출현 기록 없음", "현장 조사로 확인 필요"),
}


def verdict_rule_lines() -> list[str]:
    """화면 '법령·판정 기준 안내'에 그대로 표시하는 규칙 문구 (위 상수에서 생성 → 코드와 항상 일치)."""
    e, w, i = VERDICT_LEVELS["error"], VERDICT_LEVELS["warning"], VERDICT_LEVELS["info"]
    return [
        f"{e[0]} ({e[1]}): 반경 내 조사 건수 ≥ {LOCAL_LIMIT_RECORDS}건 또는 고유 종수 ≥ {LOCAL_LIMIT_SPECIES}종 "
        f"또는 개체수 합계 ≥ {LOCAL_LIMIT_INDIVIDUALS:,}개체",
        f"{w[0]} ({w[1]}): 위 조건에 해당하지 않고 반경 내 조사 건수 ≥ 1건",
        f"{i[0]} ({i[1]}): 반경 내 조사 건수 = 0건",
        "관할 시도·지방청 산림보호구역 면적은 판정에 반영하지 않는 참고 지표입니다.",
    ]


def legal_basis_lines() -> list[str]:
    """법령 관계 안내 (일괄 이격거리 규제가 아님을 명시)."""
    return [
        "자연공원법·산림보호법·산지관리법은 '몇 m 이내 일괄 금지' 같은 이격거리 규정이 아니라, 대상지가 "
        "공원 용도지구·산림보호구역·보전산지에 편입(저촉)되는지와 그 구역·지구별 행위제한으로 판단합니다.",
        "500 m / 1.0 km / 3.0 km는 환경영향평가 동·식물상 현황조사의 영향권(직접·일반·광역) 구분을 참고한 사전 스크리닝 "
        "범위이며, 법정 개발 금지 거리가 아닙니다.",
        "따라서 이 화면은 '구역 저촉 확인(Step 1) + 영향권 생물자원 스크리닝(Step 2)'을 묶은 규칙형 참고 진단이며, "
        "AI 모델 판단이 아니고 법정 보호종 등급도 포함하지 않습니다. 최종 판단은 관계 법령에 따른 인허가·협의 절차로 정해집니다.",
    ]


def evaluate_pre_verdict(
    in_radius_df: pd.DataFrame,
    kpi: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """영향권 생물자원 스크리닝 1차 판정 (반경 내 건수·종수·개체수만 사용, kpi는 호환용)."""
    n = int(len(in_radius_df))
    species = int(in_radius_df["분류명"].nunique()) if n else 0
    individuals = int(in_radius_df["개체수"].sum()) if n else 0
    stats = {"records": n, "species": species, "individuals": individuals}
    observed = f"반경 내 조사 {n:,}건 · {species:,}종 · {individuals:,}개체"

    def _result(variant: str, reason: str) -> dict[str, Any]:
        label, action = VERDICT_LEVELS[variant]
        return {"label": label, "action": action, "full_label": f"{label} ({action})",
                "variant": variant, "reason": reason, **stats}

    if n == 0:
        return _result("info", "선택 반경·분류 조건에 조사 기록이 없습니다. 기록이 없다는 것이 서식하지 않는다는 뜻은 "
                               "아니므로 현장 조사로 확인이 필요합니다.")
    hits = [
        text for ok, text in [
            (n >= LOCAL_LIMIT_RECORDS, f"조사 건수 {n:,}건 ≥ {LOCAL_LIMIT_RECORDS}건"),
            (species >= LOCAL_LIMIT_SPECIES, f"고유 종수 {species:,}종 ≥ {LOCAL_LIMIT_SPECIES}종"),
            (individuals >= LOCAL_LIMIT_INDIVIDUALS, f"개체수 {individuals:,}개체 ≥ {LOCAL_LIMIT_INDIVIDUALS:,}개체"),
        ] if ok
    ]
    if hits:
        return _result("error", f"{observed}. 기준 초과: {', '.join(hits)}.")
    return _result("warning", f"{observed}. 중점 검토 기준(건수 {LOCAL_LIMIT_RECORDS}건·종수 {LOCAL_LIMIT_SPECIES}종·"
                              f"개체수 {LOCAL_LIMIT_INDIVIDUALS:,}개체) 미만이며 출현이 확인되었습니다.")


def build_legal_checklist(in_radius_df: pd.DataFrame, radius_m: int) -> list[tuple[str, str, str]]:
    """Step 3 필수 법령 검토 체크리스트: (법령, 확인 사항, 이 앱에서의 상태)."""
    names = in_radius_df["분류명"].dropna().unique().tolist() if not in_radius_df.empty else []
    shown = ", ".join(names[:8]) + (f" 외 {len(names) - 8}종" if len(names) > 8 else "")
    species_state = (
        f"대조 대상 {len(names)}종: {shown}" if names else "반경 내 출현 기록 없음 → 현장 조사 결과로 대조"
    )
    items = [
        ("자연공원법", "공원 용도지구(공원자연보존지구·공원자연환경지구 등) 편입 여부와 행위허가 대상인지 확인",
         "용도지구도 미수록 → 공원용도지구도 별도 확인"),
        ("산림보호법·산지관리법", "산림보호구역·보전산지(임업용·공익용) 경계 저촉 여부 확인",
         "경계 폴리곤 미수록 → 산지정보시스템·토지이용계획확인서 별도 확인"),
        ("야생생물법·자연유산법", "반경 내 출현 종의 멸종위기 야생생물 Ⅰ·Ⅱ급 및 천연기념물 해당 여부 대조",
         species_state),
        ("환경영향평가법", "사업 면적·유형에 따른 환경영향평가 또는 소규모 환경영향평가 대상 여부 확인",
         "사업 면적·유형 정보 필요 → 사업계획 확정 후 확인"),
    ]
    if radius_m == 500:
        items.append(("문화유산법·자연유산법", "인근 지정 문화유산·자연유산 주변 역사문화환경 보존지역 해당 여부 확인",
                      "문화유산 위치 미수록 → 국가유산 공간정보 별도 확인"))
    return items


def build_review_summary(
    kpi: dict[str, Any],
    q2_meta: dict[str, Any],
    in_radius_df: pd.DataFrame | None = None,
    radius_m: int | None = None,
    exclude_exotic: bool = False,
    exotic_count: int = 0,
    verdict: dict[str, Any] | None = None,
) -> str:
    """사전 협의 기초 요약 문안을 생성한다."""
    basis = exotic_basis_label(exclude_exotic)
    if exclude_exotic and exotic_count:
        basis_note = f"미분류(외래꽃사슴) {exotic_count:,}건 제외"
    elif exotic_count:
        basis_note = f"미분류(외래꽃사슴) {exotic_count:,}건 포함"
    else:
        basis_note = ""
    base_text = (
        f"[{kpi['park_name']} 권역 사전 진단 요약 · {basis}] "
        f"2024년 생물자원 조사 결과 총 {kpi['record_count']:,}건"
        + (f"({basis_note})" if basis_note else "")
        + f"에서 고유 종 {kpi['unique_species']}종(총 {kpi['total_individuals']:,}개체)이 확인되었으며, "
        f"최다 분류군은 '{kpi['top_taxon']}'({kpi['top_taxon_pct']}%)이고 "
        f"조사 정점은 {q2_meta['peak_month']}월({q2_meta['peak_count']}건)입니다. "
        f"참고로 연계 관할인 {kpi['local_region']} 전체 산림보호구역은 {kpi['local_total_ha']:,} ha"
        f"(산림유전자원 {kpi['local_genetic_pct']}%), "
        f"{kpi['agency_region']}은 {kpi['agency_total_ha']:,} ha"
        f"(산림유전자원 {kpi['agency_genetic_ha']:,} ha, {kpi['agency_genetic_pct']}%)로 집계됩니다."
    )
    if in_radius_df is not None and radius_m is not None:
        v = verdict or evaluate_pre_verdict(in_radius_df)
        ctx = RADIUS_CONTEXT.get(radius_m)
        zone = f"{ctx['zone']}({ctx['short']})" if ctx else "선택 반경"
        checks = "; ".join(f"{law}: {item}" for law, item, _ in build_legal_checklist(in_radius_df, radius_m))
        base_text += (
            f" [Step 1 구역 저촉] 경계·용도지구 데이터가 없어 판단하지 않았으며, 공원용도지구도·산지정보시스템으로 "
            f"별도 확인이 필요합니다."
            f" [Step 2 영향권 스크리닝] 반경 {radius_m:,}m {zone} 내 조사 {v['records']:,}건 · {v['species']:,}종 · "
            f"{v['individuals']:,}개체가 확인되어 1차 판정은 '{v['full_label']}'입니다."
            f" [Step 3 관련 법령 확인 사항] {checks}."
            " 본 판정은 일괄 이격거리 규제가 아닌 구역 저촉 확인과 환경영향평가 영향권 개념에 기반한 규칙형 참고 진단으로, "
            "AI 모델 판단이 아니며 법정 보호종 등급은 포함하지 않습니다."
        )
    return base_text


# ---------------------------------------------------------------------------
# 메인 대시보드(개요) 집계
# ---------------------------------------------------------------------------

# 조회 기간 프리셋: 데이터는 2024년 1~11월 조사분만 존재한다.
PERIOD_OPTIONS: dict[str, tuple[int, int]] = {
    "2024년 전체": (1, 12),
    "상반기 (1~6월)": (1, 6),
    "하반기 (7~11월)": (7, 12),
}
ALL_PARKS_LABEL = "전체 국립공원"
ALL_TAXA_LABEL = "전체 분류군"


def filter_bio_records(
    bio_df: pd.DataFrame,
    period: str = "2024년 전체",
    park: str = ALL_PARKS_LABEL,
    taxon: str = ALL_TAXA_LABEL,
) -> pd.DataFrame:
    """조회 기간·국립공원·분류군 필터를 적용한 생물자원 기록을 반환한다."""
    start, end = PERIOD_OPTIONS.get(period, (1, 12))
    month = bio_df["조사월"]
    mask = month.between(start, end).fillna(False).astype(bool)
    if park != ALL_PARKS_LABEL:
        mask &= bio_df["국립공원"] == park
    if taxon != ALL_TAXA_LABEL:
        mask &= bio_df["생물분류"] == taxon
    return bio_df.loc[mask]


def get_period_months(period: str) -> list[int]:
    """조회 기간에 해당하는 월 목록 (데이터 범위인 11월까지)."""
    start, end = PERIOD_OPTIONS.get(period, (1, 12))
    return list(range(start, min(end, 11) + 1))


def get_top_species(records: pd.DataFrame, top_n: int = 5) -> pd.DataFrame:
    """출현 기록 건수 기준 상위 N개 생물종(분류명)을 반환한다."""
    if records.empty:
        return pd.DataFrame(columns=["분류명", "생물분류", "건수"])
    return (
        records.groupby("분류명", as_index=False)
        .agg(생물분류=("생물분류", "first"), 건수=("분류명", "count"))
        .sort_values(by=["건수", "분류명"], ascending=[False, True])
        .head(top_n)
        .reset_index(drop=True)
    )


def get_monthly_taxon_trend(
    records: pd.DataFrame,
    months: list[int],
    top_n: int = 3,
) -> pd.DataFrame:
    """월별 × 상위 N개 분류군 조사 건수 표 (index=조사월, columns=생물분류)."""
    if records.empty:
        return pd.DataFrame(index=months)
    top_taxa = records["생물분류"].value_counts().head(top_n).index.tolist()
    pivot = (
        records.loc[records["생물분류"].isin(top_taxa)]
        .groupby(["조사월", "생물분류"])
        .size()
        .unstack(fill_value=0)
        .reindex(index=months, fill_value=0)
    )
    return pivot[[t for t in top_taxa if t in pivot.columns]]


def get_region_area_share(forest_df: pd.DataFrame) -> pd.DataFrame:
    """시도별(공사유림·타부처국유림) 산림보호구역 면적과 시도 합계 대비 비중(%)."""
    regions = forest_df.loc[forest_df["분류"] != "산림청소관국유림"].copy()
    total = int(regions["전체면적(ha)"].sum())
    regions["면적비중(%)"] = (
        (regions["전체면적(ha)"] / total * 100).round(1) if total > 0 else 0.0
    )
    return regions.sort_values(by="전체면적(ha)", ascending=False).reset_index(drop=True)


def _josa_i_ga(word: str) -> str:
    """받침 유무에 따라 '이'/'가'를 붙인다."""
    last = word[-1] if word else ""
    has_batchim = "가" <= last <= "힣" and (ord(last) - 0xAC00) % 28 != 0
    return f"{word}{'이' if has_batchim else '가'}"


def _quoted_subject(word: str) -> str:
    """'단어'에 받침에 맞는 주격 조사를 붙인다. 예: '오소리'가, '자란초'가, '노루'가."""
    return f"'{word}'{_josa_i_ga(word)[len(word):]}"


def build_dashboard_insights(
    records: pd.DataFrame,
    region_share: pd.DataFrame,
    scope_label: str,
) -> list[tuple[str, str]]:
    """대시보드 인사이트(제목, 설명)를 실제 집계값에 대한 규칙으로 생성한다."""
    insights: list[tuple[str, str]] = []
    if records.empty:
        insights.append(("해당 기록 없음", f"{scope_label} 조건에 해당하는 생물자원 기록이 없습니다."))
    else:
        total = len(records)
        top = get_top_species(records, top_n=1).iloc[0]
        pct = int(top["건수"]) / total * 100
        meaning = (
            "한 종에 기록이 몰려 있어, 분류군 비율을 볼 때 이 종의 영향을 함께 고려해야 합니다."
            if pct >= 20
            else "특정 종 한 곳에 크게 쏠리지 않은 분포입니다."
        )
        insights.append(
            ("출현 기록의 종 편중",
             f"{scope_label}에서 {_quoted_subject(str(top['분류명']))} {int(top['건수']):,}건({pct:.1f}%)으로 가장 많습니다. {meaning}")
        )
        individuals = records.groupby("분류명")["개체수"].sum()
        if individuals.sum() > 0 and individuals.idxmax() != top["분류명"]:
            share = individuals.max() / individuals.sum() * 100
            insights.append(
                ("건수와 개체수의 차이",
                 f"개체수는 {_quoted_subject(str(individuals.idxmax()))} {int(individuals.max()):,}개체({share:.1f}%)로 1위입니다. "
                 "조사 건수만으로 서식 규모를 판단하면 안 됩니다.")
            )
        by_month = records["조사월"].value_counts()
        month_pct = by_month.max() / total * 100
        insights.append(
            ("조사 시기 집중",
             f"{int(by_month.idxmax())}월에 {int(by_month.max()):,}건({month_pct:.1f}%)이 기록됐습니다. "
             "조사 횟수의 영향이 섞여 있어 생물 활동량으로 단정할 수 없습니다.")
        )

    if not region_share.empty:
        first = region_share.iloc[0]
        insights.append(
            ("보호구역 면적과 유전자원 비중",
             f"시도 중 {_josa_i_ga(str(first['지역']))} {int(first['전체면적(ha)']):,} ha({first['면적비중(%)']}%)로 가장 넓지만, "
             f"그중 산림유전자원 보호구역 비중은 {first['유전자원비중(%)']}%입니다.")
        )
    return insights


# ---------------------------------------------------------------------------
# 공간 진단: 사용자 좌표 입력
# ---------------------------------------------------------------------------
KOREA_LAT_RANGE = (32.5, 39.5)
KOREA_LON_RANGE = (123.5, 132.5)


def parse_coordinate_text(text: str) -> tuple[float, float] | str:
    """'36.5399, 127.8369' 같은 문자열을 (위도, 경도)로 변환한다. 실패하면 오류 메시지를 반환한다.

    쉼표·공백·괄호 구분을 모두 허용하고, '경도, 위도' 순서로 입력해도 자동으로 바로잡는다.
    """
    import re

    numbers = re.findall(r"-?\d+(?:\.\d+)?", text or "")
    if len(numbers) != 2:
        return "위도와 경도 숫자 두 개를 입력해 주세요. 예: 36.5399, 127.8369"
    a, b = float(numbers[0]), float(numbers[1])
    lat, lon = (b, a) if a > 90 else (a, b)
    if not (KOREA_LAT_RANGE[0] <= lat <= KOREA_LAT_RANGE[1] and KOREA_LON_RANGE[0] <= lon <= KOREA_LON_RANGE[1]):
        return f"대한민국 범위를 벗어난 좌표입니다 (위도 {lat}, 경도 {lon})."
    return round(lat, 6), round(lon, 6)


def build_extra_points(
    edited: pd.DataFrame,
    center_lat: float,
    center_lon: float,
    radius_m: int,
) -> pd.DataFrame:
    """사용자가 입력한 추가 지점 표를 지도용 데이터(이름·좌표·거리·반경 내 여부)로 정리한다."""
    columns = ["lat", "lon", "name", "desc", "거리(m)", "반경내"]
    if edited is None or edited.empty:
        return pd.DataFrame(columns=columns)
    pts = edited.copy()
    pts["위도"] = pd.to_numeric(pts["위도"], errors="coerce")
    pts["경도"] = pd.to_numeric(pts["경도"], errors="coerce")
    pts = pts.dropna(subset=["위도", "경도"])
    pts = pts.loc[
        pts["위도"].between(*KOREA_LAT_RANGE) & pts["경도"].between(*KOREA_LON_RANGE)
    ].reset_index(drop=True)
    if pts.empty:
        return pd.DataFrame(columns=columns)

    names = [
        str(n).strip() if pd.notna(n) and str(n).strip() else f"지점 {i + 1}"
        for i, n in enumerate(pts.get("이름", pd.Series([None] * len(pts))))
    ]
    dist = [
        round(haversine_meters(center_lat, center_lon, float(la), float(lo)), 1)
        for la, lo in zip(pts["위도"], pts["경도"])
    ]
    inside = [d <= radius_m for d in dist]
    return pd.DataFrame(
        {
            "lat": pts["위도"].astype(float),
            "lon": pts["경도"].astype(float),
            "name": names,
            "desc": [
                f"위도 {la:.5f} · 경도 {lo:.5f}<br/>기준 좌표에서 {d:,.0f} m ({'반경 안' if i else '반경 밖'})"
                for la, lo, d, i in zip(pts["위도"], pts["경도"], dist, inside)
            ],
            "거리(m)": dist,
            "반경내": inside,
        }
    )
