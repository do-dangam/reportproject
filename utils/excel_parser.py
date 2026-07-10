from io import BytesIO

import pandas as pd


def _cell_str(value) -> str:
    if value is None or (isinstance(value, float) and pd.isna(value)):
        return ""
    text = str(value).strip()
    if text.endswith(".0"):
        try:
            number = float(text)
            if number == int(number):
                return str(int(number))
        except ValueError:
            pass
    return text


def _clean_dataframe(df: pd.DataFrame) -> pd.DataFrame:
    """빈 행·열을 제거하고 셀 값을 정리합니다."""
    if df.empty:
        return df

    cleaned = pd.DataFrame([[_cell_str(v) for v in row] for row in df.values])
    row_mask = cleaned.apply(lambda row: any(cell != "" for cell in row), axis=1)
    cleaned = cleaned.loc[row_mask]

    if cleaned.empty:
        return cleaned

    col_mask = cleaned.apply(lambda col: any(value != "" for value in col), axis=0)
    cleaned = cleaned.loc[:, col_mask].reset_index(drop=True)
    return cleaned


def _format_record(headers: list[str], values: list[str]) -> str:
    lines: list[str] = []
    for header, value in zip(headers, values):
        header = header.strip()
        value = value.strip()
        if not value:
            continue
        if header:
            lines.append(f"  · {header}: {value}")
        else:
            lines.append(f"  · {value}")
    return "\n".join(lines)


def _format_row_fallback(cells: list[str]) -> str:
    non_empty = [cell for cell in cells if cell]
    if not non_empty:
        return ""
    if len(non_empty) == 1:
        return f"  · {non_empty[0]}"
    if len(non_empty) == 2:
        return f"  · {non_empty[0]}: {non_empty[1]}"
    return "  · " + " / ".join(non_empty)


def _format_sheet(df: pd.DataFrame, sheet_name: str) -> str:
    df = _clean_dataframe(df)
    if df.empty:
        return ""

    rows = [[_cell_str(cell) for cell in row] for row in df.values.tolist()]
    max_cols = max(len(row) for row in rows)
    rows = [(row + [""] * max_cols)[:max_cols] for row in rows]

    lines = [f"【{sheet_name}】", ""]
    first_row = rows[0]
    header_candidates = [cell for cell in first_row if cell]

    if len(header_candidates) >= 2:
        headers = first_row
        record_no = 0
        for row in rows[1:]:
            if not any(cell.strip() for cell in row):
                continue
            block = _format_record(headers, row)
            if not block:
                continue
            record_no += 1
            lines.extend([f"[{record_no}]", block, ""])
    else:
        record_no = 0
        for row in rows:
            block = _format_row_fallback(row)
            if not block:
                continue
            record_no += 1
            lines.extend([f"[{record_no}]", block, ""])

    return "\n".join(lines).strip()


def extract_text_from_excel(uploaded_file) -> str:
    """엑셀 파일(.xlsx)의 모든 시트를 읽어 정리된 텍스트로 변환합니다."""
    file_bytes = uploaded_file.read()
    excel = pd.ExcelFile(BytesIO(file_bytes))

    sections: list[str] = []
    for sheet_name in excel.sheet_names:
        df = pd.read_excel(excel, sheet_name=sheet_name, header=None)
        sheet_text = _format_sheet(df, sheet_name)
        if sheet_text:
            sections.append(sheet_text)

    if not sections:
        return ""

    return ("\n" + ("─" * 40) + "\n\n").join(sections)
