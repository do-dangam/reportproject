import re

# IPv4 주소
_IPV4_PATTERN = re.compile(
    r"\b(?:(?:25[0-5]|2[0-4]\d|[01]?\d\d?)\.){3}"
    r"(?:25[0-5]|2[0-4]\d|[01]?\d\d?)\b"
)

# password, pw, 비밀번호 등 키워드 뒤 값 (:, =, 공백 구분)
_CREDENTIAL_KEYWORDS = (
    r"password|passwd|pwd|\bpw\b|secret|token|api[_-]?key|"
    r"비밀번호|패스워드|비번|암호"
)
_CREDENTIAL_PATTERN = re.compile(
    rf"(?i)((?:{_CREDENTIAL_KEYWORDS})(?:\s*[:=]\s*|\s+))(\S+)"
)

# user:password@host 형태
_URL_CREDENTIAL_PATTERN = re.compile(
    r"([a-zA-Z0-9_.+-]+):([^@\s]+)@"
)


def count_sensitive_items(text: str) -> tuple[int, int]:
    """민감 정보(IP, 인증정보) 건수를 반환합니다."""
    ip_count = len(_IPV4_PATTERN.findall(text))
    cred_count = len(_CREDENTIAL_PATTERN.findall(text)) + len(
        _URL_CREDENTIAL_PATTERN.findall(text)
    )
    return ip_count, cred_count


def mask_sensitive_text(text: str) -> str:
    """IP, 패스워드(PW) 등 민감 정보를 *** 로 마스킹합니다."""
    masked = _IPV4_PATTERN.sub("***", text)
    masked = _CREDENTIAL_PATTERN.sub(r"\1***", masked)
    masked = _URL_CREDENTIAL_PATTERN.sub(r"\1:***@", masked)
    return masked
