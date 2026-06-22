"""소싱 에이전트 — CC 라이선스 영상을 검색하고 쇼츠 적합도를 점수화한다.

저작권 안전장치: creative_commons_only=True 면 YouTube Data API 의
videoLicense=creativeCommon 필터로 재사용 허용 영상만 가져온다.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from typing import Any

from googleapiclient.discovery import build

from ..config import Config
from ..llm import LLM


@dataclass
class Candidate:
    video_id: str
    title: str
    channel: str
    url: str
    duration: float
    license: str
    description: str = ""
    score: int = 0
    reason: str = ""
    extra: dict[str, Any] = field(default_factory=dict)


def _parse_iso8601_duration(s: str) -> float:
    m = re.match(r"PT(?:(\d+)H)?(?:(\d+)M)?(?:(\d+)S)?", s or "")
    if not m:
        return 0.0
    h, mi, se = (int(x) if x else 0 for x in m.groups())
    return h * 3600 + mi * 60 + se


class SourcingAgent:
    def __init__(self, cfg: Config, llm: LLM) -> None:
        self.cfg = cfg
        self.llm = llm
        if not cfg.youtube_api_key:
            raise RuntimeError("YOUTUBE_API_KEY 가 설정되지 않았습니다 (.env 확인).")
        self.yt = build("youtube", "v3", developerKey=cfg.youtube_api_key)

    def search(self) -> list[Candidate]:
        s = self.cfg.sourcing
        cc_only = s.get("creative_commons_only", True)
        max_n = s.get("max_candidates", 20)
        per_query = max(1, max_n // max(1, len(s.get("queries", ["meme"]))))

        candidates: list[Candidate] = []
        for query in s.get("queries", ["meme"]):
            params = dict(
                q=query, part="id", type="video", maxResults=per_query,
                videoEmbeddable="true", order="viewCount",
            )
            if cc_only:
                params["videoLicense"] = "creativeCommon"
            resp = self.yt.search().list(**params).execute()
            ids = [it["id"]["videoId"] for it in resp.get("items", [])
                   if it["id"].get("videoId")]
            candidates.extend(self._hydrate(ids))
        return self._dedupe(candidates)

    def _hydrate(self, ids: list[str]) -> list[Candidate]:
        if not ids:
            return []
        resp = self.yt.videos().list(
            part="snippet,contentDetails,status,statistics",
            id=",".join(ids),
        ).execute()
        out = []
        max_dur = self.cfg.sourcing.get("max_source_duration", 600)
        for it in resp.get("items", []):
            dur = _parse_iso8601_duration(it["contentDetails"].get("duration", ""))
            lic = it["status"].get("license", "youtube")
            if self.cfg.sourcing.get("creative_commons_only", True) and lic != "creativeCommon":
                continue
            if dur > max_dur or dur < 3:
                continue
            sn = it["snippet"]
            out.append(Candidate(
                video_id=it["id"],
                title=sn.get("title", ""),
                channel=sn.get("channelTitle", ""),
                url=f"https://www.youtube.com/watch?v={it['id']}",
                duration=dur,
                license=lic,
                description=sn.get("description", "")[:500],
                extra={"stats": it.get("statistics", {})},
            ))
        return out

    @staticmethod
    def _dedupe(cands: list[Candidate]) -> list[Candidate]:
        seen, out = set(), []
        for c in cands:
            if c.video_id not in seen:
                seen.add(c.video_id)
                out.append(c)
        return out

    def score(self, cands: list[Candidate]) -> list[Candidate]:
        """Claude로 쇼츠 적합도/화제성을 0~100 점수화하고 정렬한다."""
        topic = self.cfg.channel.get("topic", "")
        for c in cands:
            prompt = (
                f"채널 주제: {topic}\n"
                f"영상 제목: {c.title}\n채널: {c.channel}\n길이(초): {c.duration:.0f}\n"
                f"조회수 등: {c.extra.get('stats', {})}\n설명: {c.description}\n\n"
                "이 영상이 '일본어 자막 쇼츠'로 편집했을 때 화제성과 채널 주제 적합도가 "
                "얼마나 될지 0~100 으로 평가하라. "
                '형식: {"score": <int>, "reason": "<한국어 한 줄>"}'
            )
            try:
                res = self.llm.json(prompt, model=self.cfg.llm.get("judge_model"))
                c.score = int(res.get("score", 0))
                c.reason = str(res.get("reason", ""))
            except Exception as e:  # 점수화 실패해도 파이프라인은 계속
                c.score, c.reason = 0, f"평가 실패: {e}"
        cands.sort(key=lambda x: x.score, reverse=True)
        return cands

    def run(self) -> list[Candidate]:
        cands = self.search()
        cands = self.score(cands)
        min_score = self.cfg.sourcing.get("min_score", 60)
        return [c for c in cands if c.score >= min_score]
