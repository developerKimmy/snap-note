"""모델 호출. 다른 모델(Claude API 등)로 바꿀 때는 LLMClient 모양만 맞추면 된다."""

from dataclasses import dataclass
from typing import Protocol

import httpx


@dataclass
class Reply:
    text: str
    input_tokens: int
    output_tokens: int
    elapsed_ms: int


class LLMClient(Protocol):
    name: str

    def ask(self, system: str, user: str, *, max_new_tokens: int, temperature: float) -> Reply: ...


class LocalAPIClient:
    """llm/app 의 FastAPI 서버(/ask)를 부른다."""

    def __init__(self, base_url: str = "http://localhost:8000"):
        self._http = httpx.Client(base_url=base_url, timeout=300)
        try:
            health = self._http.get("/health").json()
        except httpx.HTTPError as e:
            raise RuntimeError(
                f"LLM 서버({base_url})에 연결할 수 없습니다. llm/ 에서 서버를 먼저 띄워 주세요."
            ) from e
        if health.get("status") != "ok":
            raise RuntimeError(f"LLM 서버가 준비되지 않았습니다: {health}")
        self.name = health["model"]

    def ask(self, system: str, user: str, *, max_new_tokens: int, temperature: float) -> Reply:
        res = self._http.post(
            "/ask",
            json={
                "system": system,
                "question": user,
                "max_new_tokens": max_new_tokens,
                "temperature": temperature,
            },
        )
        if res.status_code != 200:
            raise RuntimeError(f"LLM 서버 오류 {res.status_code}: {res.text}")
        d = res.json()
        return Reply(d["answer"], d["input_tokens"], d["output_tokens"], d["elapsed_ms"])
