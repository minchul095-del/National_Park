"""원천 공공데이터 로드, 정제 및 권역 매핑 모듈.

Data/ 디렉토리의 원본 Excel/CSV 파일은 읽기 전용으로만 사용한다.
"""

from __future__ import annotations

from pathlib import Path
from typing import Final

import pandas as pd
import streamlit as st

PROJECT_ROOT: Final[Path] = Path(__file__).resolve().parent.parent
DEFAULT_BIO_PATH: Final[Path] = PROJECT_ROOT / "Data" / "국립공원_생물자원현황_2024.csv.xlsx"
DEFAULT_FOREST_ZONE_PATH: Final[Path] = (
    PROJECT_ROOT / "Data" / "산림청_산림보호구역 지정현황_20211231.csv"
)

BIO_SHEET_NAME: Final[str] = "국립공원_생물자원현황_2024"

# 국립공원별 관할 시도(공사유림·타부처국유림) 및 지방산림청(산림청소관국유림) 매핑
PARK_REGION_MAP: Final[dict[str, dict[str, str]]] = {
    "속리산": {"local": "충청북도", "agency": "중부지방청"},
    "오대산": {"local": "강원도", "agency": "동부지방청"},
    "변산반도": {"local": "전라북도", "agency": "서부지방청"},
}

FOREST_AREA_COLUMNS: Final[list[str]] = [
    "재해방지보호구역(ha)",
    "생활환경보호구역(ha)",
    "경관보호구역(ha)",
    "1종수원함양보호구역(ha)",
    "2종수원함양보호구역(ha)",
    "3종수원함양보호구역(ha)",
    "산림유전자원 보호구역(ha)",
]


class DataLoadError(FileNotFoundError):
    """원천 데이터 파일을 찾을 수 없거나 읽을 수 없을 때 발생하는 예외."""


def _parse_excel_serial_or_date(series: pd.Series) -> pd.Series:
    """Excel 일련번호 또는 날짜(datetime/문자열)를 datetime Series로 변환한다."""
    if pd.api.types.is_datetime64_any_dtype(series):
        return pd.to_datetime(series, errors="coerce")

    parsed = pd.Series(pd.NaT, index=series.index, dtype="datetime64[ns]")
    for idx, val in series.items():
        if pd.isna(val):
            continue
        if isinstance(val, (int, float)) and 1 <= float(val) <= 100000:
            parsed.at[idx] = pd.to_datetime(float(val), unit="D", origin="1899-12-30")
        elif isinstance(val, str) and val.strip().isdigit() and 1 <= int(val.strip()) <= 100000:
            parsed.at[idx] = pd.to_datetime(int(val.strip()), unit="D", origin="1899-12-30")
        else:
            parsed.at[idx] = pd.to_datetime(val, errors="coerce")
    return parsed


def _clean_bio_dataframe(df: pd.DataFrame) -> pd.DataFrame:
    """국립공원 생물자원 현황 DataFrame을 정제한다."""
    cleaned = df.copy()
    cleaned.columns = [str(col).strip() for col in cleaned.columns]

    text_cols = ["국립공원", "생물분류", "종명", "학명", "분류명", "조사위치", "조사주소"]
    for col in text_cols:
        if col in cleaned.columns:
            cleaned[col] = cleaned[col].apply(
                lambda x: str(x).strip() if pd.notna(x) and str(x).strip() != "" else pd.NA
            )

    # 생물분류 결측 보정 (예: 속리산 외래꽃사슴 130건 -> '미분류(외래꽃사슴)')
    missing_taxa = cleaned["생물분류"].isna()
    if missing_taxa.any():
        cleaned.loc[missing_taxa, "생물분류"] = cleaned.loc[missing_taxa, "분류명"].apply(
            lambda sp: f"미분류({sp})" if pd.notna(sp) else "미분류"
        )

    # 조사위치 결측 시 조사주소로 Fallback
    if "조사위치" in cleaned.columns and "조사주소" in cleaned.columns:
        cleaned["조사위치"] = cleaned["조사위치"].fillna(cleaned["조사주소"])

    # 수치형 컬럼 강제 변환
    for num_col in ["경도", "위도", "개체수"]:
        if num_col in cleaned.columns:
            cleaned[num_col] = pd.to_numeric(cleaned[num_col], errors="coerce")
    if "개체수" in cleaned.columns:
        cleaned["개체수"] = cleaned["개체수"].fillna(0).astype(int)

    # 조사일자 변환 및 조사월 파생
    parsed_dt = _parse_excel_serial_or_date(cleaned["조사일자"])
    cleaned["조사일자_dt"] = parsed_dt
    cleaned["조사월"] = parsed_dt.dt.month.astype("Int64")
    cleaned["조사일자"] = parsed_dt.dt.strftime("%Y-%m-%d")

    return cleaned


def _clean_forest_zone_dataframe(df: pd.DataFrame) -> pd.DataFrame:
    """산림청 산림보호구역 지정현황 DataFrame을 정제하고 파생 지표를 계산한다."""
    cleaned = df.copy()
    cleaned.columns = [str(col).strip() for col in cleaned.columns]

    for col in ["분류", "지역", "지역영문명"]:
        if col in cleaned.columns:
            cleaned[col] = cleaned[col].astype(str).str.strip()

    # 지역명 내부 공백 정규화 (예: '경 기도' -> '경기도', '동부지방청   ' -> '동부지방청')
    if "지역" in cleaned.columns:
        cleaned["지역"] = cleaned["지역"].str.replace(r"\s+", "", regex=True)

    # 7개 면적 컬럼 결측치 0 치환 및 수치형 변환
    for col in FOREST_AREA_COLUMNS:
        if col in cleaned.columns:
            cleaned[col] = pd.to_numeric(cleaned[col], errors="coerce").fillna(0).astype(int)

    # 파생 지표 계산
    cleaned["전체면적(ha)"] = cleaned[FOREST_AREA_COLUMNS].sum(axis=1)
    cleaned["수원함양합계(ha)"] = (
        cleaned["1종수원함양보호구역(ha)"]
        + cleaned["2종수원함양보호구역(ha)"]
        + cleaned["3종수원함양보호구역(ha)"]
    )
    cleaned["기타보호구역(ha)"] = (
        cleaned["재해방지보호구역(ha)"]
        + cleaned["생활환경보호구역(ha)"]
        + cleaned["경관보호구역(ha)"]
    )
    cleaned["유전자원비중(%)"] = cleaned.apply(
        lambda row: round((row["산림유전자원 보호구역(ha)"] / row["전체면적(ha)"]) * 100, 1)
        if row["전체면적(ha)"] > 0
        else 0.0,
        axis=1,
    )

    return cleaned


@st.cache_data(show_spinner=False)
def load_bio_data(file_path: str | Path = DEFAULT_BIO_PATH) -> pd.DataFrame:
    """국립공원 생물자원 현황 Excel 파일을 로드하고 정제한다."""
    path = Path(file_path)
    if not path.exists():
        raise DataLoadError(
            f"생물자원 데이터 파일을 찾을 수 없습니다: {path} "
            "(Data/ 폴더 내 원본 파일 위치를 확인해 주세요.)"
        )
    try:
        raw_df = pd.read_excel(path, sheet_name=BIO_SHEET_NAME, engine="openpyxl")
    except Exception as exc:
        raise DataLoadError(f"생물자원 데이터 파일을 읽는 중 오류가 발생했습니다: {exc}") from exc

    return _clean_bio_dataframe(raw_df)


@st.cache_data(show_spinner=False)
def load_forest_zone_data(file_path: str | Path = DEFAULT_FOREST_ZONE_PATH) -> pd.DataFrame:
    """산림청 산림보호구역 지정현황 CSV 파일을 로드하고 정제한다."""
    path = Path(file_path)
    if not path.exists():
        raise DataLoadError(
            f"산림보호구역 데이터 파일을 찾을 수 없습니다: {path} "
            "(Data/ 폴더 내 원본 파일 위치를 확인해 주세요.)"
        )

    last_error: Exception | None = None
    for encoding in ("cp949", "euc-kr", "utf-8-sig", "utf-8"):
        try:
            raw_df = pd.read_csv(path, encoding=encoding)
            return _clean_forest_zone_dataframe(raw_df)
        except Exception as exc:
            last_error = exc

    raise DataLoadError(
        f"산림보호구역 CSV 파일을 인코딩(cp949/euc-kr/utf-8)으로 읽지 못했습니다: {last_error}"
    )


def get_linked_regions(park_name: str, bio_df: pd.DataFrame | None = None) -> dict[str, str]:
    """국립공원명과 연계된 관할 시도 및 지방산림청을 반환한다."""
    if park_name in PARK_REGION_MAP:
        return PARK_REGION_MAP[park_name]

    # 미등록 공원이 추가된 경우 조사주소의 첫 번째 시·도 토큰으로 폴백 추정
    if bio_df is not None and not bio_df.empty:
        subset = bio_df.loc[bio_df["국립공원"] == park_name, "조사주소"].dropna()
        if not subset.empty:
            first_token = str(subset.iloc[0]).split()[0]
            return {"local": first_token, "agency": "미지정"}

    return {"local": "미지정", "agency": "미지정"}
