"""Claude API 래퍼 — 텍스트 응답과 JSON 응답을 간단히 받는다."""

from __future__ import annotations

import json
import re
from typing import Any

from anthropic import Anthropic


class LLM:
    def __init__(self, api_key: str, model: str = "claude-sonnet-4-6") -> None:
        if not api_key:
            raise RuntimeError("ANTHROPIC_API_KEY 가 설정되지 않았습니다 (.env 확인).")
        self.client = Anthropic(api_key=api_key)
        self.model = model

    def text(self, prompt: str, *, system: str | None = None, model: str | None = None,
             max_tokens: int = 1024) -> str:
        msg = self.client.messages.create(
            model=model or self.model,
            max_tokens=max_tokens,
            system=system or "",
            messages=[{"role": "user", "content": prompt}],
        )
        return "".join(b.text for b in msg.content if b.type == "text").strip()

    def json(self, prompt: str, *, system: str | None = None, model: str | None = None,
             max_tokens: int = 1024) -> Any:
        """JSON 응답을 파싱. 코드펜스/잡음이 섞여도 첫 JSON 블록을 추출한다."""
        sys = (system or "") + "\n\n반드시 유효한 JSON만 출력하라. 설명·코드펜스 금지."
        raw = self.text(prompt, system=sys.strip(), model=model, max_tokens=max_tokens)
        return _extract_json(raw)


def _extract_json(raw: str) -> Any:
    raw = raw.strip()
    # 코드펜스 제거
    raw = re.sub(r"^```(?:json)?\s*|\s*```$", "", raw, flags=re.MULTILINE).strip()
    try:
        return json.loads(raw)
    except json.JSONDecodeError:
        pass
    # 본문 중 첫 번째 {...} 또는 [...] 블록 추출
    match = re.search(r"(\{.*\}|\[.*\])", raw, flags=re.DOTALL)
    if match:
        return json.loads(match.group(1))
    raise ValueError(f"JSON 파싱 실패:\n{raw[:500]}")
