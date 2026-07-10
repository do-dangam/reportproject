import json
import os
import re
from typing import Any

from google import genai

from config.constants import AI_EXTRACT_FIELDS, GEMINI_MODEL

_EMPTY_RESULT = {field: "" for field in AI_EXTRACT_FIELDS}


def _build_prompt(text: str) -> str:
    fields_description = "\n".join(f'- "{field}": string' for field in AI_EXTRACT_FIELDS)
    return f"""당신은 인프라 장애/작업 내역 분석 전문가입니다.
아래 텍스트에서 지정된 필드만 추출하여 JSON 객체로 반환하세요.

[규칙]
1. 텍스트에 명시되지 않았거나 모호한 정보는 반드시 빈 문자열 "" 로 반환하세요. 절대 추측하지 마세요.
2. 응답은 유효한 JSON 객체 하나만 반환하세요. 설명, 마크다운, 코드블록을 포함하지 마세요.
3. 접수날짜는 YYYY-MM-DD 형식, 접수시간은 HH:MM 형식을 사용하세요.
4. 응답일시, 처리완료일시는 YYYY-MM-DD HH:MM 형식을 사용하세요.
5. 구분은 장애, 요청, 지원 등 텍스트에 나온 값을 그대로 사용하세요.

[추출 필드]
{fields_description}

[분석 대상 텍스트]
{text}
"""


def _parse_json_response(raw_text: str) -> dict[str, Any]:
    text = raw_text.strip()
    if text.startswith("```"):
        text = re.sub(r"^```(?:json)?\s*", "", text, flags=re.IGNORECASE)
        text = re.sub(r"\s*```$", "", text)

    try:
        parsed, _ = json.JSONDecoder().raw_decode(text)
    except json.JSONDecodeError:
        match = re.search(r"\{.*\}", text, re.DOTALL)
        if not match:
            raise ValueError("AI 응답에서 JSON을 찾을 수 없습니다.") from None
        parsed, _ = json.JSONDecoder().raw_decode(match.group())

    if not isinstance(parsed, dict):
        raise ValueError("AI 응답이 JSON 객체가 아닙니다.")

    return parsed


def _normalize_result(parsed: dict[str, Any]) -> dict[str, str]:
    result = dict(_EMPTY_RESULT)
    for field in AI_EXTRACT_FIELDS:
        value = parsed.get(field, "")
        if value is None:
            result[field] = ""
        else:
            result[field] = str(value).strip()
    return result


def _format_api_error(exc: Exception) -> str:
    message = str(exc)
    if "401" in message or "UNAUTHENTICATED" in message or "invalid authentication" in message.lower():
        return (
            "Gemini API 인증에 실패했습니다 (401).\n\n"
            "· AI Studio에서 발급한 키가 `AQ.` 로 시작하는 **신규 인증 키**인 경우,\n"
            "  최신 Google GenAI SDK가 필요합니다. (앱에 반영 완료)\n"
            "· `.env`에 `GEMINI_API_KEY=키값` 형식으로 저장했는지 확인하세요.\n"
            "· 키 앞뒤 따옴표·공백·줄바꿈이 없어야 합니다.\n"
            "· 키 변경 후 Streamlit을 **완전히 재시작** (`Ctrl+C` 후 다시 실행)하세요.\n"
            "· [Google AI Studio](https://aistudio.google.com/apikey)에서 API Key를 다시 발급해 보세요."
        )
    if "429" in message or "quota" in message.lower() or "ResourceExhausted" in type(exc).__name__:
        return (
            "Gemini API 무료 사용 한도를 초과했습니다.\n\n"
            "· 무료 티어는 모델별 **일일 요청 횟수 제한**(약 20회)이 있습니다.\n"
            "· 개발·테스트 중 반복 호출 시 금방 소진될 수 있습니다.\n"
            "· 15~30초 후 다시 시도하거나, 내일 한도가 리셋될 때까지 기다려 주세요.\n"
            "· [Google AI Studio](https://aistudio.google.com/)에서 사용량·결제 설정을 확인할 수 있습니다.\n\n"
            "AI 없이도 우측 폼에 **직접 입력** 후 CSV 저장은 가능합니다."
        )
    return f"AI 분석 중 오류가 발생했습니다: {message}"


def _get_api_key() -> str:
    """로컬(.env) 및 Streamlit Cloud(secrets) 환경에서 API 키를 읽습니다."""
    api_key = os.getenv("GEMINI_API_KEY", "").strip()
    if api_key and api_key != "your_gemini_api_key_here":
        return api_key

    try:
        import streamlit as st

        secret_key = str(st.secrets.get("GEMINI_API_KEY", "")).strip()
        if secret_key and secret_key != "your_gemini_api_key_here":
            return secret_key
    except Exception:
        pass

    return ""


def extract_fields_from_text(text: str) -> dict[str, str]:
    """Gemini API를 호출해 작업 내역 필드를 추출합니다."""
    api_key = _get_api_key()
    if not api_key:
        raise ValueError(
            "Gemini API 키가 설정되지 않았습니다. "
            "로컬은 `.env`, Streamlit Cloud는 Secrets에 `GEMINI_API_KEY`를 설정하세요."
        )

    client = genai.Client(api_key=api_key)

    try:
        response = client.models.generate_content(
            model=GEMINI_MODEL,
            contents=_build_prompt(text),
            config={
                "temperature": 0.1,
                "response_mime_type": "application/json",
            },
        )
    except Exception as exc:
        raise ValueError(_format_api_error(exc)) from exc

    if not response.text:
        raise ValueError("AI 응답이 비어 있습니다.")

    parsed = _parse_json_response(response.text)
    return _normalize_result(parsed)
