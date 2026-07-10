from datetime import date

import pandas as pd

from config.constants import STATUS_OPTIONS
from utils.csv_handler import read_csv

PENDING_STATUSES = ["대기", "진행중"]


def load_dashboard_dataframe() -> pd.DataFrame:
    """CSV를 읽고 대시보드용 datetime 컬럼을 추가합니다."""
    df = read_csv()
    if df.empty:
        return df

    df = df.fillna("")
    df["접수일시_parsed"] = pd.to_datetime(
        df["접수날짜"].astype(str).str.strip() + " " + df["접수시간"].astype(str).str.strip(),
        errors="coerce",
    )
    df["처리완료일시_parsed"] = pd.to_datetime(
        df["처리완료일시"].astype(str).str.strip(),
        errors="coerce",
    )
    df["소요시간_시간"] = (
        df["처리완료일시_parsed"] - df["접수일시_parsed"]
    ).dt.total_seconds() / 3600
    return df


def get_filter_options(df: pd.DataFrame, column: str, defaults: list[str]) -> list[str]:
    if df.empty or column not in df.columns:
        return defaults
    values = sorted({str(v).strip() for v in df[column].unique() if str(v).strip()})
    for item in defaults:
        if item not in values:
            values.append(item)
    return values


def filter_dataframe(
    df: pd.DataFrame,
    date_from: date,
    date_to: date,
    customers: list[str],
    categories: list[str],
    vendors: list[str],
    statuses: list[str],
) -> pd.DataFrame:
    if df.empty:
        return df

    filtered = df.copy()
    if "접수일시_parsed" in filtered.columns:
        start = pd.Timestamp(date_from)
        end = pd.Timestamp(date_to) + pd.Timedelta(days=1) - pd.Timedelta(seconds=1)
        filtered = filtered[filtered["접수일시_parsed"].between(start, end, inclusive="both")]

    if customers:
        filtered = filtered[filtered["고객사"].isin(customers)]
    if categories:
        filtered = filtered[filtered["구분"].isin(categories)]
    if vendors:
        filtered = filtered[filtered["담당업체"].isin(vendors)]
    if statuses:
        filtered = filtered[filtered["처리상태"].isin(statuses)]

    return filtered


def weekly_trend_chart(df: pd.DataFrame) -> pd.DataFrame:
    if df.empty or "접수일시_parsed" not in df.columns:
        return pd.DataFrame(columns=["주차", "건수"])

    valid = df[df["접수일시_parsed"].notna()].copy()
    if valid.empty:
        return pd.DataFrame(columns=["주차", "건수"])

    valid["주차"] = valid["접수일시_parsed"].dt.strftime("%Y-W%U")
    chart_df = valid.groupby("주차").size().reset_index(name="건수").sort_values("주차")
    return chart_df.set_index("주차")


def status_count_chart(df: pd.DataFrame) -> pd.DataFrame:
    if df.empty:
        return pd.DataFrame(columns=["처리상태", "건수"])
    chart_df = (
        df.groupby("처리상태", dropna=False)
        .size()
        .reset_index(name="건수")
        .sort_values("건수", ascending=False)
    )
    return chart_df.set_index("처리상태")


def vendor_count_chart(df: pd.DataFrame) -> pd.DataFrame:
    if df.empty:
        return pd.DataFrame(columns=["담당업체", "건수"])
    chart_df = (
        df.groupby("담당업체", dropna=False)
        .size()
        .reset_index(name="건수")
        .sort_values("건수", ascending=False)
    )
    return chart_df.set_index("담당업체")


def category_count_chart(df: pd.DataFrame) -> pd.DataFrame:
    if df.empty:
        return pd.DataFrame(columns=["구분", "건수"])
    chart_df = (
        df.groupby("구분", dropna=False)
        .size()
        .reset_index(name="건수")
        .sort_values("건수", ascending=False)
    )
    return chart_df.set_index("구분")


def compute_kpis(df: pd.DataFrame) -> dict:
    total = len(df)
    pending = len(df[df["처리상태"].isin(PENDING_STATUSES)]) if not df.empty else 0

    completed_rows = df[df["소요시간_시간"].notna() & (df["소요시간_시간"] >= 0)]
    if completed_rows.empty:
        avg_hours = None
    else:
        avg_hours = completed_rows["소요시간_시간"].mean()

    completed_count = len(df[df["처리상태"] == "처리완료"]) if not df.empty else 0
    completion_rate = (completed_count / total * 100) if total else 0

    return {
        "total": total,
        "pending": pending,
        "completed": completed_count,
        "completion_rate": completion_rate,
        "avg_hours": avg_hours,
    }


def compute_top_insights(df: pd.DataFrame) -> list[str]:
    """필터된 데이터에서 한눈에 보이는 편중·이상 징후를 문장으로 반환합니다."""
    if df.empty:
        return []

    insights: list[str] = []
    total = len(df)

    top_customer = df["고객사"].value_counts()
    if not top_customer.empty:
        name, count = top_customer.index[0], int(top_customer.iloc[0])
        share = count / total * 100
        if share >= 35:
            insights.append(f"**{name}** 접수가 **{count}건({share:.0f}%)**로 가장 많습니다.")

    top_vendor = df["담당업체"].value_counts()
    if not top_vendor.empty:
        name, count = top_vendor.index[0], int(top_vendor.iloc[0])
        share = count / total * 100
        if share >= 40:
            insights.append(f"**{name}** 담당 건수가 **{count}건({share:.0f}%)**로 집중되어 있습니다.")

    pending = len(df[df["처리상태"].isin(PENDING_STATUSES)])
    if pending / total >= 0.4:
        insights.append(f"미처리(대기·진행중)가 **{pending}건**으로 전체의 **{pending / total * 100:.0f}%**입니다.")

    if "접수일시_parsed" in df.columns:
        valid = df[df["접수일시_parsed"].notna()].copy()
        if not valid.empty:
            valid["주차"] = valid["접수일시_parsed"].dt.strftime("%Y-W%U")
            top_week = valid["주차"].value_counts()
            if not top_week.empty:
                week, wcount = top_week.index[0], int(top_week.iloc[0])
                wshare = wcount / len(valid) * 100
                if wshare >= 30:
                    insights.append(f"**{week}** 주차에 **{wcount}건({wshare:.0f}%)**이 몰려 있습니다.")

    return insights[:3]


def customer_count_chart(df: pd.DataFrame) -> pd.DataFrame:
    if df.empty:
        return pd.DataFrame(columns=["고객사", "건수"])
    chart_df = (
        df.groupby("고객사", dropna=False)
        .size()
        .reset_index(name="건수")
        .sort_values("건수", ascending=False)
    )
    return chart_df.set_index("고객사")


def display_dataframe(df: pd.DataFrame) -> pd.DataFrame:
    hidden_columns = {"접수일시_parsed", "처리완료일시_parsed", "소요시간_시간"}
    columns = [col for col in df.columns if col not in hidden_columns]
    return df[columns].copy()
