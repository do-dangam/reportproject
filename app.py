import streamlit as st

from components.dashboard_tab import render_dashboard_tab
from components.input_tab import render_input_tab
from config.constants import APP_TITLE  # .env 로드 포함

st.set_page_config(
    page_title=APP_TITLE,
    page_icon="📊",
    layout="wide",
)

st.title(APP_TITLE)
st.caption("비정형 인프라 작업 내역을 AI로 분석·취합하고 대시보드로 시각화합니다.")

input_tab, dashboard_tab = st.tabs(["데이터 입력 및 취합", "통계 대시보드"])

with input_tab:
    render_input_tab()

with dashboard_tab:
    render_dashboard_tab()
