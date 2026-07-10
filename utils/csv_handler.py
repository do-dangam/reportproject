import csv
from datetime import date, datetime, time
from typing import Any

import pandas as pd

from config.constants import CSV_COLUMNS, CSV_FILE_PATH, REQUIRED_FIELDS, VENDOR_OPTIONS


def parse_date(value: str) -> date | None:
    if not value or not str(value).strip():
        return None
    text = str(value).strip()
    for fmt in ("%Y-%m-%d", "%Y/%m/%d", "%Y.%m.%d"):
        try:
            return datetime.strptime(text[:10], fmt).date()
        except ValueError:
            continue
    return None


def parse_time(value: str) -> time | None:
    if not value or not str(value).strip():
        return None
    text = str(value).strip()
    for fmt in ("%H:%M:%S", "%H:%M"):
        try:
            return datetime.strptime(text, fmt).time()
        except ValueError:
            continue
    return None


def parse_datetime(value: str) -> tuple[date | None, time | None]:
    if not value or not str(value).strip():
        return None, None
    text = str(value).strip()
    for fmt in (
        "%Y-%m-%d %H:%M:%S",
        "%Y-%m-%d %H:%M",
        "%Y/%m/%d %H:%M",
        "%Y-%m-%dT%H:%M:%S",
        "%Y-%m-%dT%H:%M",
    ):
        try:
            parsed = datetime.strptime(text, fmt)
            return parsed.date(), parsed.time().replace(second=0, microsecond=0)
        except ValueError:
            continue
    return parse_date(text), None


def format_date(value: date | None) -> str:
    return value.isoformat() if value else ""


def format_time(value: time | None) -> str:
    return value.strftime("%H:%M") if value else ""


def format_datetime(value: date | None, time_value: time | None) -> str:
    if not value:
        return ""
    if not time_value:
        return format_date(value)
    return f"{format_date(value)} {format_time(time_value)}"


def validate_required_fields(row: dict[str, Any]) -> list[str]:
    missing: list[str] = []
    for field in REQUIRED_FIELDS:
        if not str(row.get(field, "")).strip():
            missing.append(field)
    return missing


def ensure_csv_exists() -> None:
    if not CSV_FILE_PATH.exists() or CSV_FILE_PATH.stat().st_size == 0:
        with CSV_FILE_PATH.open("w", newline="", encoding="utf-8-sig") as file:
            csv.writer(file).writerow(CSV_COLUMNS)


def read_csv() -> pd.DataFrame:
    ensure_csv_exists()
    return pd.read_csv(CSV_FILE_PATH, encoding="utf-8-sig")


def get_vendor_options() -> list[str]:
    """기본 담당업체 + CSV에 저장된 업체명 목록을 반환합니다."""
    options = list(VENDOR_OPTIONS)
    try:
        df = read_csv()
        if not df.empty and "담당업체" in df.columns:
            for value in df["담당업체"].dropna().astype(str):
                vendor = value.strip()
                if vendor and vendor not in options:
                    options.append(vendor)
    except Exception:
        pass
    return options


def append_row(row: dict[str, Any]) -> None:
    ensure_csv_exists()
    ordered = [str(row.get(column, "")).strip() for column in CSV_COLUMNS]
    with CSV_FILE_PATH.open("a", newline="", encoding="utf-8-sig") as file:
        csv.writer(file).writerow(ordered)
