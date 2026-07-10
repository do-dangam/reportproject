import streamlit as st

from components.data_form import render_data_form
from config.constants import SECURITY_WARNING
from services.gemini_extractor import extract_fields_from_text
from services.masking import count_sensitive_items, mask_sensitive_text
from utils.excel_parser import extract_text_from_excel


def _init_session_state() -> None:
    defaults = {
        "source_text": "",
        "last_upload_id": None,
        "masked_text": "",
        "ai_result": None,
        "ai_error": None,
        "form_ai_synced": False,
    }
    for key, value in defaults.items():
        if key not in st.session_state:
            st.session_state[key] = value


def _run_ai_analysis() -> None:
    source_text = st.session_state.source_text.strip()
    if not source_text:
        st.session_state.ai_error = "분석할 텍스트를 입력하거나 엑셀을 업로드하세요."
        st.session_state.ai_result = None
        return

    masked_text = mask_sensitive_text(source_text)
    st.session_state.masked_text = masked_text
    st.session_state.ai_error = None
    st.session_state.form_ai_synced = False

    try:
        with st.spinner("Gemini AI가 텍스트를 분석하는 중..."):
            st.session_state.ai_result = extract_fields_from_text(masked_text)
    except Exception as exc:
        st.session_state.ai_result = None
        st.session_state.ai_error = str(exc)


def _render_source_input() -> None:
    st.markdown("#### 원본 데이터 입력")

    uploaded_file = st.file_uploader(
        "엑셀 파일 업로드 (.xlsx)",
        type=["xlsx"],
        help="작업계획서 등 엑셀 파일을 드래그 앤 드롭하거나 선택하세요.",
    )

    if uploaded_file is not None:
        upload_id = (uploaded_file.name, uploaded_file.size)
        if st.session_state.last_upload_id != upload_id:
            try:
                st.session_state.source_text = extract_text_from_excel(uploaded_file)
                st.session_state.last_upload_id = upload_id
                st.session_state.ai_result = None
                st.session_state.ai_error = None
                st.session_state.masked_text = ""
                st.session_state.form_ai_synced = False
                st.success(f"엑셀에서 텍스트를 추출했습니다: {uploaded_file.name}")
            except Exception as exc:
                st.error(f"엑셀 파일을 읽는 중 오류가 발생했습니다: {exc}")

    st.warning(SECURITY_WARNING)

    if st.session_state.source_text.strip():
        with st.expander("정리된 내용 미리보기", expanded=False):
            st.code(st.session_state.source_text, language=None)

    source_text = st.text_area(
        "원본 텍스트 (편집 가능)",
        value=st.session_state.source_text,
        height=360,
        placeholder="엑셀 업로드 또는 메일·메신저 본문을 여기에 붙여넣으세요.",
        label_visibility="collapsed",
    )
    st.session_state.source_text = source_text

    char_count = len(st.session_state.source_text.strip())
    st.caption(f"입력된 텍스트: {char_count:,}자 · 엑셀 업로드 시 항목별로 정리되어 표시됩니다.")

    if st.session_state.source_text.strip():
        live_masked = mask_sensitive_text(st.session_state.source_text)
        ip_found, cred_found = count_sensitive_items(st.session_state.source_text)

        if live_masked != st.session_state.source_text:
            st.caption(f"🔒 자동 마스킹 대상 감지: IP {ip_found}건, 인증정보 {cred_found}건")
        else:
            st.caption("🔒 자동 마스킹 대상이 감지되지 않았습니다.")

        with st.expander("마스킹된 텍스트 미리보기 (API 전송용)", expanded=live_masked != st.session_state.source_text):
            st.code(live_masked, language=None)
            st.caption("AI 분석 시 위 마스킹된 텍스트가 Gemini API로 전송됩니다.")

    if st.button("AI 자동 분류 및 채우기", type="primary", use_container_width=True):
        _run_ai_analysis()


def render_input_tab() -> None:
    """데이터 입력 및 취합 탭."""
    _init_session_state()

    st.subheader("데이터 입력 및 취합")

    left_col, right_col = st.columns(2)

    with left_col:
        _render_source_input()

    with right_col:
        render_data_form()
