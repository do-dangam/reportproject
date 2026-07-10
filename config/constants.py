from pathlib import Path

from dotenv import load_dotenv

PROJECT_ROOT = Path(__file__).resolve().parent.parent
load_dotenv(PROJECT_ROOT / ".env")
CSV_FILE_PATH = PROJECT_ROOT / "INFRA_RawData.csv"

CSV_COLUMNS = [
    "고객사",
    "접수날짜",
    "접수시간",
    "응답일시",
    "구분",
    "HOSTNAME",
    "요청부서",
    "요청자",
    "담당업체",
    "장애/요청내용",
    "원인분석",
    "처리내역",
    "처리상태",
    "처리완료일시",
    "비고",
]

REQUIRED_FIELDS = [
    "고객사",
    "접수날짜",
    "접수시간",
    "구분",
    "HOSTNAME",
    "담당업체",
    "장애/요청내용",
    "원인분석",
    "처리상태",
]

CUSTOMER_OPTIONS = ["계열사 A", "계열사 B", "계열사 C", "계열사 D"]
VENDOR_OPTIONS = ["담당업체 A", "담당업체 B", "담당업체 C"]
CATEGORY_OPTIONS = ["장애", "요청", "지원"]
STATUS_OPTIONS = ["대기", "진행중", "처리완료"]

APP_TITLE = "장애 처리 내역 취합 자동화 대시보드"

SECURITY_WARNING = (
    "※ IP, PW(패스워드), 비밀번호 등 민감 정보는 반드시 텍스트 창에서 마스킹 처리 후 분석을 요청하세요."
)

AI_EXTRACT_FIELDS = [
    "접수날짜",
    "접수시간",
    "응답일시",
    "구분",
    "HOSTNAME",
    "요청부서",
    "요청자",
    "장애/요청내용",
    "원인분석",
    "처리내역",
    "처리완료일시",
]

GEMINI_MODEL = "gemini-3.5-flash"
