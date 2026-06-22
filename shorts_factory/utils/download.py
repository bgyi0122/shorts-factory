"""yt-dlp 래퍼 — 후보 영상을 내려받는다."""

from __future__ import annotations

import subprocess
from pathlib import Path


def download_video(url: str, out_dir: Path, video_id: str) -> Path:
    """영상을 mp4로 내려받아 경로를 반환. yt-dlp 필요."""
    out_dir.mkdir(parents=True, exist_ok=True)
    out_template = str(out_dir / f"{video_id}.%(ext)s")
    cmd = [
        "yt-dlp",
        "-f", "bestvideo[ext=mp4][height<=1920]+bestaudio[ext=m4a]/best[ext=mp4]/best",
        "--merge-output-format", "mp4",
        "--no-playlist",
        "-o", out_template,
        url,
    ]
    subprocess.run(cmd, check=True)
    result = out_dir / f"{video_id}.mp4"
    if not result.exists():
        # 확장자가 다르게 떨어진 경우 대비
        matches = list(out_dir.glob(f"{video_id}.*"))
        if matches:
            return matches[0]
        raise FileNotFoundError(f"다운로드 결과를 찾을 수 없음: {video_id}")
    return result
