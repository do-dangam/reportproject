import streamlit as st

from config.constants import (
    CATEGORY_OPTIONS,
    CSV_COLUMNS,
    CUSTOMER_OPTIONS,
    STATUS_OPTIONS,
)
from utils.csv_handler import (
    append_row,
    format_date,
    format_datetime,
    format_time,
    get_vendor_options,
    parse_date,
    parse_datetime,
    parse_time,
    validate_required_fields,
)

_FORM_PREFIX = "form_"
_FORM_VERSION = 2


def _form_key(name: str) -> str:
    return f"{_FORM_PREFIX}{name}"


def _init_vendor_options() -> None:
    if "vendor_options" not in st.session_state:
        st.session_state.vendor_options = get_vendor_options()


def _migrate_form_widgets() -> None:
    """위젯 타입 변경 시 이전 session_state 키를 정리합니다."""
    if st.session_state.get("form_widget_version") == _FORM_VERSION:
        return

    legacy_keys = [key for key in list(st.session_state) if key.startswith(_FORM_PREFIX)]
    for key in legacy_keys:
        del st.session_state[key]

    st.session_state.form_widget_version = _FORM_VERSION
    st.session_state.vendor_options = get_vendor_options()


def _set_text_field(field: str, value: str) -> None:
    if value:
        st.session_state[_form_key(field)] = value


def _set_selectbox(field: str, value: str, options: list[str]) -> None:
    if not value:
        return
    if value not in options:
        st.session_state[_form_key(field)] = value
        st.session_state[_form_key(f"{field}_options")] = [value, *options]
    else:
        st.session_state[_form_key(field)] = value


def sync_ai_result_to_form(ai_result: dict[str, str]) -> None:
    """AI 추출 결과를 폼 위젯 session_state에 반영합니다."""
    _set_selectbox("구분", ai_result.get("구분", ""), CATEGORY_OPTIONS)

    receipt_date = parse_date(ai_result.get("접수날짜", ""))
    receipt_time = parse_time(ai_result.get("접수시간", ""))
    if not receipt_date and ai_result.get("접수날짜", ""):
        receipt_date, receipt_time = parse_datetime(ai_result.get("접수날짜", ""))
    if receipt_date:
        st.session_state[_form_key("접수날짜")] = receipt_date
    if receipt_time:
        st.session_state[_form_key("접수시간")] = receipt_time

    response_date, response_time = parse_datetime(ai_result.get("응답일시", ""))
    has_response = bool(response_date or response_time)
    st.session_state[_form_key("응답일시_사용")] = has_response
    if response_date:
        st.session_state[_form_key("응답날짜")] = response_date
    if response_time:
        st.session_state[_form_key("응답시간")] = response_time

    complete_date, complete_time = parse_datetime(ai_result.get("처리완료일시", ""))
    st.session_state[_form_key("처리완료_사용")] = bool(complete_date or complete_time)
    if complete_date:
        st.session_state[_form_key("처리완료날짜")] = complete_date
    if complete_time:
        st.session_state[_form_key("처리완료시간")] = complete_time

    text_fields = [
        "HOSTNAME",
        "요청부서",
        "요청자",
        "장애/요청내용",
        "원인분석",
        "처리내역",
    ]
    for field in text_fields:
        _set_text_field(field, ai_result.get(field, ""))


def reset_form() -> None:
    """폼 및 AI 결과를 초기화합니다."""
    keys_to_delete = [
        key
        for key in st.session_state
        if key.startswith(_FORM_PREFIX) or key in {"ai_result", "ai_error", "form_ai_synced", "masked_text"}
    ]
    for key in keys_to_delete:
        del st.session_state[key]


def _collect_row() -> dict[str, str]:
    use_response = st.session_state.get(_form_key("응답일시_사용"), False)
    response_datetime = ""
    if use_response:
        response_datetime = format_datetime(
            st.session_state.get(_form_key("응답날짜")),
            st.session_state.get(_form_key("응답시간")),
        )

    use_complete = st.session_state.get(_form_key("처리완료_사용"), False)
    complete_datetime = ""
    if use_complete:
        complete_datetime = format_datetime(
            st.session_state.get(_form_key("처리완료날짜")),
            st.session_state.get(_form_key("처리완료시간")),
        )

    return {
        "고객사": st.session_state.get(_form_key("고객사"), ""),
        "접수날짜": format_date(st.session_state.get(_form_key("접수날짜"))),
        "접수시간": format_time(st.session_state.get(_form_key("접수시간"))),
        "응답일시": response_datetime,
        "구분": st.session_state.get(_form_key("구분"), ""),
        "HOSTNAME": st.session_state.get(_form_key("HOSTNAME"), ""),
        "요청부서": st.session_state.get(_form_key("요청부서"), ""),
        "요청자": st.session_state.get(_form_key("요청자"), ""),
        "담당업체": st.session_state.get(_form_key("담당업체_선택"), ""),
        "장애/요청내용": st.session_state.get(_form_key("장애/요청내용"), ""),
        "원인분석": st.session_state.get(_form_key("원인분석"), ""),
        "처리내역": st.session_state.get(_form_key("처리내역"), ""),
        "처리상태": st.session_state.get(_form_key("처리상태"), ""),
        "처리완료일시": complete_datetime,
        "비고": st.session_state.get(_form_key("비고"), ""),
    }


def _render_vendor_field() -> None:
    st.markdown("**담당업체 ***")
    st.selectbox(
        "담당업체 선택",
        options=st.session_state.vendor_options,
        key=_form_key("담당업체_선택"),
        label_visibility="collapsed",
    )
    st.caption("목록에 없는 업체는 아래에서 추가할 수 있습니다.")

    add_col1, add_col2 = st.columns([4, 1])
    with add_col1:
        new_vendor = st.text_input(
            "새 담당업체",
            placeholder="예: OO시스템",
            key=_form_key("담당업체_신규"),
        )
    with add_col2:
        st.write("")
        st.write("")
        if st.button("목록 추가", key=_form_key("담당업체_추가"), use_container_width=True):
            vendor_name = new_vendor.strip()
            if not vendor_name:
                st.warning("추가할 업체명을 입력하세요.")
            elif vendor_name in st.session_state.vendor_options:
                st.session_state[_form_key("담당업체_선택")] = vendor_name
                st.info(f"'{vendor_name}'은(는) 이미 목록에 있습니다.")
            else:
                st.session_state.vendor_options.append(vendor_name)
                st.session_state[_form_key("담당업체_선택")] = vendor_name
                st.rerun()


def render_data_form() -> None:
    """데이터 폼 및 CSV 저장 UI."""
    _migrate_form_widgets()
    _init_vendor_options()

    st.markdown("#### 데이터 폼")

    if st.session_state.get("ai_result") and not st.session_state.get("form_ai_synced"):
        sync_ai_result_to_form(st.session_state.ai_result)
        st.session_state.form_ai_synced = True
        filled = sum(1 for value in st.session_state.ai_result.values() if value)
        st.success(f"AI 추출 결과 {filled}개 항목을 폼에 반영했습니다.")

    if st.session_state.get("ai_error"):
        st.error(st.session_state.ai_error)

    category_options = st.session_state.get(
        _form_key("구분_options"), CATEGORY_OPTIONS
    )

    st.selectbox("고객사 *", CUSTOMER_OPTIONS, key=_form_key("고객사"))

    col1, col2 = st.columns(2)
    with col1:
        st.date_input("접수날짜 *", key=_form_key("접수날짜"))
    with col2:
        st.time_input("접수시간 *", key=_form_key("접수시간"))

    st.checkbox(
        "응답일시 입력 (처리 완료 후 업데이트 시 체크)",
        key=_form_key("응답일시_사용"),
    )
    if st.session_state.get(_form_key("응답일시_사용"), False):
        col3, col4 = st.columns(2)
        with col3:
            st.date_input("응답일시 (날짜)", key=_form_key("응답날짜"))
        with col4:
            st.time_input("응답일시 (시간)", key=_form_key("응답시간"))

    st.selectbox("구분 *", category_options, key=_form_key("구분"))
    st.text_input("HOSTNAME *", key=_form_key("HOSTNAME"))

    col5, col6 = st.columns(2)
    with col5:
        st.text_input("요청부서", key=_form_key("요청부서"))
    with col6:
        st.text_input("요청자", key=_form_key("요청자"))

    _render_vendor_field()
    st.text_area("장애/요청내용 *", key=_form_key("장애/요청내용"), height=100)
    st.text_area("원인분석 *", key=_form_key("원인분석"), height=80)
    st.text_area("처리내역 (조치사항)", key=_form_key("처리내역"), height=80)

    st.selectbox("처리상태 *", STATUS_OPTIONS, key=_form_key("처리상태"))

    st.checkbox("처리완료일시 입력", key=_form_key("처리완료_사용"))
    if st.session_state.get(_form_key("처리완료_사용"), False):
        col7, col8 = st.columns(2)
        with col7:
            st.date_input("처리완료일시 (날짜)", key=_form_key("처리완료날짜"))
        with col8:
            st.time_input("처리완료일시 (시간)", key=_form_key("처리완료시간"))

    st.text_input("비고", key=_form_key("비고"))

    if st.button("데이터 시트에 행 추가", type="primary", use_container_width=True):
        row = _collect_row()
        missing = validate_required_fields(row)
        if missing:
            st.error("필수 항목이 누락되었습니다: " + ", ".join(missing))
        else:
            append_row(row)
            st.session_state.vendor_options = get_vendor_options()
            st.success("INFRA_RawData.csv에 저장되었습니다.")
            reset_form()
            st.rerun()

    with st.expander("저장 데이터 미리보기", expanded=False):
        preview = _collect_row()
        for column in CSV_COLUMNS:
            value = preview.get(column, "")
            st.text(f"{column}: {value or '(비어 있음)'}")
