import os
from typing import Any
from urllib.parse import urlsplit

import httpx

API_URL = os.environ.get("IDOL_API_URL", "http://127.0.0.1:8000").rstrip("/")
CHAT_READ_TIMEOUT = 510.0
MESSAGES = {
    401: "로그인이 만료됐어요. 다시 로그인해 주세요.",
    403: "이 작업을 할 권한이 없어요.",
    404: "요청한 항목을 찾을 수 없어요.",
    409: "이미 등록된 항목이에요.",
    422: "입력 내용을 다시 확인해 주세요.",
    502: "지금은 해온이 답하기 어려워요. 잠시 뒤 다시 시도해 주세요.",
    503: "대화 모델이 설정되지 않았어요.",
}


class ApiError(Exception):
    def __init__(self, status: int | None, message: str):
        super().__init__(message)
        self.status = status


def request(
    method: str,
    path: str,
    *,
    token: str | None = None,
    data: dict | None = None,
    params: dict | None = None,
    read_timeout: float = 10.0,
) -> Any:
    headers = {"Authorization": f"Bearer {token}"} if token else {}
    try:
        response = httpx.request(
            method,
            f"{API_URL}{path}",
            headers=headers,
            json=data,
            params=params,
            timeout=httpx.Timeout(read_timeout, connect=4.0, write=10.0, pool=4.0),
        )
    except httpx.TimeoutException as exc:
        raise ApiError(
            None, "응답이 늦어지고 있어요. 잠시 뒤 다시 시도해 주세요."
        ) from exc
    except httpx.RequestError as exc:
        raise ApiError(
            None, "API 서버에 연결할 수 없어요. 서버가 켜져 있는지 확인해 주세요."
        ) from exc
    if not response.is_success:
        raise ApiError(
            response.status_code,
            MESSAGES.get(response.status_code, "요청을 처리하지 못했어요."),
        )
    if response.status_code == 204:
        return None
    return response.json()


def image_url(path: str | None) -> str | None:
    if not path:
        return None
    url = urlsplit(path)
    if url.scheme or url.netloc or not url.path.startswith(("/profiles/", "/photos/")):
        return None
    return f"{API_URL}{path}"
