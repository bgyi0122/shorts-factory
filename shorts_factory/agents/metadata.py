"""메타데이터 에이전트 — 제목/해시태그/설명 생성 (어그로지만 주제 연관 유지)."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

from ..config import Config
from ..llm import LLM


@dataclass
class Metadata:
    title: str = ""
    hashtags: list[str] = field(default_factory=list)
    description: str = ""
    raw: dict[str, Any] = field(default_factory=dict)


class MetadataAgent:
    def __init__(self, cfg: Config, llm: LLM) -> None:
        self.cfg = cfg
        self.llm = llm

    def run(self, source_title: str, ja_caption_sample: str, credit_url: str) -> Metadata:
        topic = self.cfg.channel.get("topic", "")
        prompt = (
            f"채널 주제: {topic}\n"
            f"원본 제목: {source_title}\n"
            f"자막 내용 일부(일본어): {ja_caption_sample[:300]}\n\n"
            "이 일본어 자막 쇼츠의 메타데이터를 만들어라. 규칙:\n"
            "- title: 일본어. 클릭을 부르되(어그로) 채널 주제·영상 내용에서 벗어나지 않게. "
            "허위·과장 낚시 금지. 40자 이내.\n"
            "- hashtags: 8~12개. 화제성 태그와 주제 연관 태그를 섞되, 영상과 무관한 "
            "유행 태그 남발 금지. #쇼츠 계열 일본어 태그(#shorts 등) 포함.\n"
            "- description: 일본어 2~3줄. 마지막 줄에 반드시 원작 출처 표기.\n\n"
            f"원작 출처 URL: {credit_url}\n\n"
            '형식: {"title": "...", "hashtags": ["#..", ...], "description": "..."}'
        )
        res = self.llm.json(prompt, model=self.cfg.llm.get("judge_model"))
        tags = [t if t.startswith("#") else f"#{t}" for t in res.get("hashtags", [])]
        desc = res.get("description", "")
        if credit_url not in desc:
            desc = f"{desc}\n\n出典 / Source: {credit_url}"
        return Metadata(
            title=res.get("title", source_title),
            hashtags=tags,
            description=desc,
            raw=res,
        )
