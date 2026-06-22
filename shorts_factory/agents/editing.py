"""편집 에이전트 — 원본을 9:16 세로 쇼츠로 변환하고 길이를 자른다."""

from __future__ import annotations

from pathlib import Path

from ..config import Config, PROCESSED_DIR
from ..utils import ffmpeg


class EditingAgent:
    def __init__(self, cfg: Config) -> None:
        self.cfg = cfg

    def run(self, src: Path, video_id: str) -> Path:
        e = self.cfg.editing
        dst = PROCESSED_DIR / f"{video_id}_vertical.mp4"
        ffmpeg.to_vertical(
            src, dst,
            width=e.get("target_width", 1080),
            height=e.get("target_height", 1920),
            max_duration=e.get("max_duration", 58),
            fit_mode=e.get("fit_mode", "blur"),
        )
        return dst
