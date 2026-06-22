"""ffmpeg 헬퍼 — 세로 변환, 컷, 자막 굽기, 길이 측정."""

from __future__ import annotations

import json
import subprocess
from pathlib import Path


def probe_duration(path: Path) -> float:
    out = subprocess.run(
        ["ffprobe", "-v", "quiet", "-print_format", "json", "-show_format", str(path)],
        check=True, capture_output=True, text=True,
    ).stdout
    return float(json.loads(out)["format"]["duration"])


def to_vertical(src: Path, dst: Path, *, width: int, height: int,
                max_duration: float, fit_mode: str = "blur") -> Path:
    """가로/임의 비율 영상을 9:16 세로 쇼츠로 변환하고 길이를 자른다."""
    if fit_mode == "crop":
        # 가운데를 9:16 으로 크롭 후 스케일
        vf = (
            f"crop='min(iw,ih*{width}/{height})':'min(ih,iw*{height}/{width})',"
            f"scale={width}:{height}"
        )
    else:  # blur 배경 패딩
        vf = (
            f"split[a][b];"
            f"[a]scale={width}:{height}:force_original_aspect_ratio=increase,"
            f"crop={width}:{height},boxblur=20:5[bg];"
            f"[b]scale={width}:{height}:force_original_aspect_ratio=decrease[fg];"
            f"[bg][fg]overlay=(W-w)/2:(H-h)/2"
        )
    dst.parent.mkdir(parents=True, exist_ok=True)
    cmd = [
        "ffmpeg", "-y", "-i", str(src),
        "-t", str(max_duration),
        "-filter_complex" if fit_mode != "crop" else "-vf", vf,
        "-c:v", "libx264", "-preset", "fast", "-crf", "23",
        "-c:a", "aac", "-b:a", "128k",
        "-r", "30",
        str(dst),
    ]
    subprocess.run(cmd, check=True, capture_output=True, text=True)
    return dst


def burn_subtitles(src: Path, ass_path: Path, dst: Path) -> Path:
    """ASS 자막을 영상에 굽는다."""
    dst.parent.mkdir(parents=True, exist_ok=True)
    # ass 필터는 경로 이스케이프가 까다로워 작업 디렉토리 기준 상대경로 사용
    cmd = [
        "ffmpeg", "-y", "-i", str(src),
        "-vf", f"ass={_escape_filter_path(ass_path)}",
        "-c:v", "libx264", "-preset", "fast", "-crf", "23",
        "-c:a", "copy",
        str(dst),
    ]
    subprocess.run(cmd, check=True, capture_output=True, text=True)
    return dst


def _escape_filter_path(path: Path) -> str:
    s = str(path)
    s = s.replace("\\", "\\\\").replace(":", "\\:").replace("'", "\\'")
    return s
