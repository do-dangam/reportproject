from datetime import date, timedelta

import altair as alt
import pandas as pd
import streamlit as st

from config.constants import CATEGORY_OPTIONS, CUSTOMER_OPTIONS, STATUS_OPTIONS, VENDOR_OPTIONS
from utils.dashboard_data import (
    category_count_chart,
    compute_kpis,
    compute_top_insights,
    customer_count_chart,
    display_dataframe,
    filter_dataframe,
    get_filter_options,
    load_dashboard_dataframe,
    status_count_chart,
    vendor_count_chart,
    weekly_trend_chart,
)


def _inject_dashboard_styles() -> None:
    st.markdown(
        """
        <style>
        .dash-header {
            background: linear-gradient(135deg, #1f4e79 0%, #2d6a9f 100%);
            color: white;
            padding: 1.1rem 1.3rem;
            border-radius: 12px;
            margin-bottom: 1rem;
        }
        .dash-header h3 { margin: 0; color: white !important; font-size: 1.25rem; }
        .dash-header p { margin: 0.35rem 0 0 0; opacity: 0.92; font-size: 0.9rem; }
        .kpi-box {
            background: #f8fafc;
            border: 1px solid #e2e8f0;
            border-radius: 10px;
            padding: 0.9rem 1rem;
            min-height: 96px;
        }
        .kpi-label { color: #64748b; font-size: 0.82rem; margin-bottom: 0.2rem; }
        .kpi-value { color: #0f172a; font-size: 1.55rem; font-weight: 700; }
        .kpi-sub { color: #94a3b8; font-size: 0.78rem; margin-top: 0.25rem; }
        .filter-panel {
            background: #ffffff;
            border: 1px solid #e2e8f0;
            border-radius: 12px;
            padding: 0.8rem 0.9rem;
        }
        .chart-panel {
            background: #ffffff;
            border: 1px solid #e2e8f0;
            border-radius: 12px;
            padding: 0.8rem 1rem 0.2rem 1rem;
        }
        .insight-strip {
            background: #fffbeb;
            border: 1px solid #fde68a;
            border-radius: 10px;
            padding: 0.65rem 0.9rem;
            margin: 0.4rem 0 0.9rem 0;
            font-size: 0.88rem;
            color: #78350f;
        }
        .insight-strip ul { margin: 0.25rem 0 0 1.1rem; padding: 0; }
        .insight-strip li { margin: 0.15rem 0; }
        </style>
        """,
        unsafe_allow_html=True,
    )


def _render_kpi_box(label: str, value: str, subtitle: str = "") -> None:
    sub_html = f'<div class="kpi-sub">{subtitle}</div>' if subtitle else ""
    st.markdown(
        f"""
        <div class="kpi-box">
          <div class="kpi-label">{label}</div>
          <div class="kpi-value">{value}</div>
          {sub_html}
        </div>
        """,
        unsafe_allow_html=True,
    )


def _format_avg_hours(avg_hours: float | None) -> str:
    if avg_hours is None:
        return "-"
    if avg_hours < 1:
        return f"{avg_hours * 60:.0f}분"
    return f"{avg_hours:.1f}시간"


def _render_bar_chart(chart_df: pd.DataFrame, color: str) -> None:
    if chart_df.empty:
        st.caption("표시할 데이터가 없습니다.")
        return
    st.bar_chart(chart_df, color=color)


def _render_pie_chart(chart_df: pd.DataFrame) -> None:
    if chart_df.empty:
        st.caption("표시할 데이터가 없습니다.")
        return

    plot_df = chart_df.reset_index()
    label_col = plot_df.columns[0]
    chart = (
        alt.Chart(plot_df)
        .mark_arc(innerRadius=45)
        .encode(
            theta=alt.Theta("건수:Q", stack=True),
            color=alt.Color(f"{label_col}:N", legend=alt.Legend(orient="right")),
            tooltip=[alt.Tooltip(label_col, title=label_col), alt.Tooltip("건수:Q", title="건수")],
        )
        .properties(height=280)
    )
    st.altair_chart(chart, width="stretch")


def _render_line_chart(chart_df: pd.DataFrame, color: str) -> None:
    if chart_df.empty:
        st.caption("표시할 데이터가 없습니다.")
        return
    st.line_chart(chart_df, color=color)


def _render_filters(df: pd.DataFrame) -> tuple:
    min_date = df["접수일시_parsed"].min()
    max_date = df["접수일시_parsed"].max()
    default_from = min_date.date() if pd.notna(min_date) else date.today() - timedelta(days=30)
    default_to = max_date.date() if pd.notna(max_date) else date.today()

    st.markdown('<div class="filter-panel">', unsafe_allow_html=True)
    st.markdown("**🔎 필터**")

    date_from = st.date_input("시작일", value=default_from, key="dash_date_from")
    date_to = st.date_input("종료일", value=default_to, key="dash_date_to")

    customer_options = get_filter_options(df, "고객사", CUSTOMER_OPTIONS)
    category_options = get_filter_options(df, "구분", CATEGORY_OPTIONS)
    vendor_options = get_filter_options(df, "담당업체", VENDOR_OPTIONS)
    status_options = get_filter_options(df, "처리상태", STATUS_OPTIONS)

    selected_customers = st.multiselect("고객사", customer_options, default=customer_options, key="dash_customers")
    selected_categories = st.multiselect("구분", category_options, default=category_options, key="dash_categories")
    selected_vendors = st.multiselect("담당업체", vendor_options, default=vendor_options, key="dash_vendors")
    selected_statuses = st.multiselect("처리상태", status_options, default=status_options, key="dash_statuses")

    if st.button("필터 초기화", use_container_width=True, key="dash_reset_filters"):
        for key in ["dash_date_from", "dash_date_to", "dash_customers", "dash_categories", "dash_vendors", "dash_statuses"]:
            st.session_state.pop(key, None)
        st.rerun()

    st.markdown("</div>", unsafe_allow_html=True)
    return date_from, date_to, selected_customers, selected_categories, selected_vendors, selected_statuses


def render_dashboard_tab() -> None:
    """통계 대시보드 탭."""
    _inject_dashboard_styles()

    df = load_dashboard_dataframe()
    if df.empty:
        st.info("저장된 데이터가 없습니다. **[데이터 입력 및 취합]** 탭에서 행을 추가해 주세요.")
        return

    st.markdown(
        f"""
        <div class="dash-header">
          <h3>📊 운영 현황 대시보드</h3>
          <p>총 {len(df):,}건 · INFRA_RawData.csv 기준 실시간 집계</p>
        </div>
        """,
        unsafe_allow_html=True,
    )

    filter_col, main_col = st.columns([1, 3.2], gap="medium")

    with filter_col:
        date_from, date_to, selected_customers, selected_categories, selected_vendors, selected_statuses = _render_filters(df)

    with main_col:
        if date_from > date_to:
            st.error("시작일이 종료일보다 늦을 수 없습니다.")
            return

        filtered = filter_dataframe(
            df,
            date_from=date_from,
            date_to=date_to,
            customers=selected_customers,
            categories=selected_categories,
            vendors=selected_vendors,
            statuses=selected_statuses,
        )

        kpis = compute_kpis(filtered)
        k1, k2, k3, k4 = st.columns(4)
        with k1:
            _render_kpi_box("총 접수 건수", f"{kpis['total']:,}건", "필터 적용 기준")
        with k2:
            _render_kpi_box("미처리", f"{kpis['pending']:,}건", "대기 + 진행중")
        with k3:
            _render_kpi_box("처리완료율", f"{kpis['completion_rate']:.0f}%", f"완료 {kpis['completed']:,}건")
        with k4:
            _render_kpi_box("평균 소요시간", _format_avg_hours(kpis["avg_hours"]), "완료 건 기준")

        insights = compute_top_insights(filtered)
        if insights:
            items = "".join(f"<li>{item}</li>" for item in insights)
            st.markdown(
                f'<div class="insight-strip"><strong>💡 주요 포인트</strong><ul>{items}</ul></div>',
                unsafe_allow_html=True,
            )

        overview_tab, detail_tab = st.tabs(["📈 차트 개요", "📋 Raw Data"])

        with overview_tab:
            row1_a, row1_b = st.columns(2)
            with row1_a:
                st.markdown('<div class="chart-panel">', unsafe_allow_html=True)
                st.markdown("**고객사별 접수 건수** · 막대")
                _render_bar_chart(customer_count_chart(filtered), "#2d6a9f")
                st.markdown("</div>", unsafe_allow_html=True)

            with row1_b:
                st.markdown('<div class="chart-panel">', unsafe_allow_html=True)
                st.markdown("**주차별 발생 추이** · 꺾은선")
                _render_line_chart(weekly_trend_chart(filtered), "#e67e22")
                st.markdown("</div>", unsafe_allow_html=True)

            row2_a, row2_b, row2_c = st.columns(3)
            with row2_a:
                st.markdown('<div class="chart-panel">', unsafe_allow_html=True)
                st.markdown("**처리상태 분포** · 파이")
                _render_pie_chart(status_count_chart(filtered))
                st.markdown("</div>", unsafe_allow_html=True)

            with row2_b:
                st.markdown('<div class="chart-panel">', unsafe_allow_html=True)
                st.markdown("**담당업체별 건수** · 막대")
                _render_bar_chart(vendor_count_chart(filtered), "#8e44ad")
                st.markdown("</div>", unsafe_allow_html=True)

            with row2_c:
                st.markdown('<div class="chart-panel">', unsafe_allow_html=True)
                st.markdown("**구분별 건수** · 파이")
                _render_pie_chart(category_count_chart(filtered))
                st.markdown("</div>", unsafe_allow_html=True)

        with detail_tab:
            st.caption(f"필터 적용 결과 {len(filtered):,}건")
            st.dataframe(
                display_dataframe(filtered),
                width="stretch",
                hide_index=True,
                column_config={
                    "장애/요청내용": st.column_config.TextColumn(width="medium"),
                    "원인분석": st.column_config.TextColumn(width="medium"),
                    "처리내역": st.column_config.TextColumn(width="medium"),
                },
            )
