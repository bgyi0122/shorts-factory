"""검수 패키지 에이전트 — 영상/자막/메타/라이선스를 한 폴더에 모은다.

자동 업로드는 하지 않는다. 사람이 review.json 을 확인하고 승인하면
(별도 업로드 스크립트로) 게시한다.
"""

from __future__ import annotations

import json
import shutil
from dataclasses import asdict
from pathlib import Path

from ..config import Config, REVIEW_DIR
from .metadata import Metadata
from .sourcing import Candidate


class ReviewAgent:
    def __init__(self, cfg: Config) -> None:
        self.cfg = cfg

    def run(self, cand: Candidate, final_video: Path, ass: Path,
            meta: Metadata, segs: list) -> Path:
        out_dir = REVIEW_DIR / cand.video_id
        out_dir.mkdir(parents=True, exist_ok=True)

        shutil.copy(final_video, out_dir / "final.mp4")
        if ass.exists():
            shutil.copy(ass, out_dir / "subtitles.ass")

        review = {
            "status": "pending_review",       # 사람이 approved 로 바꾸면 업로드 대상
            "auto_upload": self.cfg.review.get("auto_upload", False),
            "source": {
                "video_id": cand.video_id,
                "url": cand.url,
                "original_title": cand.title,
                "channel": cand.channel,
                "license": cand.license,      # creativeCommon 이어야 안전
                "duration_sec": cand.duration,
                "score": cand.score,
                "score_reason": cand.reason,
            },
            "metadata": asdict(meta),
            "subtitle_preview": [
                {"start": round(s.start, 2), "end": round(s.end, 2),
                 "src": s.src_text, "ja": s.ja_text}
                for s in segs[:12]
            ],
            "checklist": [
                "라이선스가 creativeCommon 인지 확인",
                "자막이 영상 내용과 맞고 허위/혐오 없는지 확인",
                "제목/해시태그가 주제에서 벗어나지 않는지 확인",
                "출처 크레딧이 설명에 포함됐는지 확인",
            ],
        }
        (out_dir / "review.json").write_text(
            json.dumps(review, ensure_ascii=False, indent=2), encoding="utf-8")
        return out_dir
