"""모든 화면이 함께 쓰는 UI 컴포넌트 (사이드바, 헤더, 카드, KPI, 인사이트)."""

from __future__ import annotations

import html
from collections.abc import Iterator
from contextlib import contextmanager

import streamlit as st

from app.theme import ICONS, NAV_ITEMS, icon, logo_svg

PAGES: list[str] = [name for name, _ in NAV_ITEMS]


def go_to(page: str) -> None:
    """사이드바 메뉴·'자세히 보기' 버튼 콜백: 현재 화면을 바꾸고 주소에도 반영한다."""
    st.session_state["nav"] = page
    st.query_params["page"] = page


def render_sidebar() -> str:
    with st.sidebar:
        st.markdown(
            f"<div class='brand'>{logo_svg()}<div class='brand-name'>산림지킴이</div>"
            "<div class='brand-sub'>FOREST INTELLIGENCE</div></div>",
            unsafe_allow_html=True,
        )
        if "nav" not in st.session_state:
            # ?page=<메뉴명> 으로 특정 화면을 바로 열 수 있다.
            requested = st.query_params.get("page", PAGES[0])
            st.session_state["nav"] = requested if requested in PAGES else PAGES[0]
        page = st.session_state["nav"]
        with st.container(key="sidenav"):
            for idx, (name, material_icon) in enumerate(NAV_ITEMS):
                st.button(
                    name,
                    key=f"nav_btn_{idx}",
                    icon=material_icon,
                    type="primary" if name == page else "tertiary",
                    width="stretch",
                    on_click=go_to,
                    args=(name,),
                )
    return page


def render_header(title: str, subtitle: str, badges: list[str]) -> None:
    badge_html = "".join(
        f"<span class='hero-badge'>{icon('calendar' if i == 0 else 'database')}{html.escape(b)}</span>"
        for i, b in enumerate(badges)
    )
    st.markdown(
        f"<section class='hero'><div class='hero-copy'><div class='hero-eyebrow'>산림지킴이 · 산림 데이터 통합 분석</div>"
        f"<h1>{html.escape(title)}</h1><p>{html.escape(subtitle)}</p></div>"
        f"<div class='hero-meta'>{badge_html}</div></section>",
        unsafe_allow_html=True,
    )


@contextmanager
def card(key: str, title: str, icon_name: str, more: str | None = None) -> Iterator[None]:
    """제목 줄(및 페이지 이동 버튼)을 가진 흰색 카드."""
    with st.container(key=f"card_{key}"):
        with st.container(key=f"cardhead_{key}", horizontal=True, vertical_alignment="center"):
            st.markdown(
                f"<div class='card-title'>{icon(icon_name)}<span>{html.escape(title)}</span></div>",
                unsafe_allow_html=True,
            )
            if more:
                st.button("자세히 보기 →", key=f"more_{key}", type="tertiary", on_click=go_to, args=(more,))
        yield


def kpi_row(key: str, cards: list[tuple[str, str, str, str, str]]) -> None:
    """(아이콘, 라벨, 값, 단위, 보조설명) 목록을 KPI 카드 한 줄로 그린다."""
    with st.container(key=f"grid_kpi_{key}"):
        for col, (icon_name, label, value, unit, sub) in zip(st.columns(len(cards), gap="small"), cards):
            col.markdown(
                f"<div class='kpi-card'><div class='kpi-icon'>{ICONS[icon_name]}</div><div>"
                f"<div class='kpi-label'>{html.escape(label)}</div>"
                f"<div class='kpi-value'>{html.escape(value)}<span class='kpi-unit'>{html.escape(unit)}</span></div>"
                f"<div class='kpi-sub'>{html.escape(sub)}</div></div></div>",
                unsafe_allow_html=True,
            )


def insight_panel(key: str, title: str, items: list[tuple[str, str]], tag: str = "규칙 기반 자동 분석") -> None:
    body = "".join(
        f"<div class='insight-item'><b>{html.escape(head)}</b><span>{html.escape(text)}</span></div>"
        for head, text in items
    )
    with st.container(key=f"insight_{key}"):
        st.markdown(
            f"<div class='insight-title'>{icon('bulb')}{html.escape(title)}"
            f"<span class='insight-tag'>{html.escape(tag)}</span></div>{body}",
            unsafe_allow_html=True,
        )


def filter_label(icon_name: str, text: str) -> None:
    st.markdown(f"<div class='filter-label'>{icon(icon_name)}{html.escape(text)}</div>", unsafe_allow_html=True)


def note(text: str) -> None:
    st.markdown(f"<p class='muted-note'>{html.escape(text)}</p>", unsafe_allow_html=True)


def csv_button(label: str, df, file_name: str, key: str, **kwargs) -> None:
    st.download_button(
        label=label,
        icon=":material/download:",
        data=df.to_csv(index=False).encode("utf-8-sig"),
        file_name=file_name,
        mime="text/csv",
        key=key,
        **kwargs,
    )
