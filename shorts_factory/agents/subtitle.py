"""자막 에이전트 — 전사 → 일본어 번역(어그로지만 주제 안 벗어남) → ASS 자막 굽기.

faster-whisper 로 타임스탬프 단위 전사한 뒤, 각 구간 텍스트를 Claude로
'주제에서 벗어나지 않으면서 시선을 끄는' 일본어 자막으로 번역한다.
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from ..config import Config, PROCESSED_DIR
from ..llm import LLM
from ..utils import ffmpeg


@dataclass
class Seg:
    start: float
    end: float
    src_text: str
    ja_text: str = ""


def _ts(t: float) -> str:
    """ASS 타임코드 H:MM:SS.cc"""
    cs = int(round(t * 100))
    h, cs = divmod(cs, 360000)
    m, cs = divmod(cs, 6000)
    s, cs = divmod(cs, 100)
    return f"{h}:{m:02d}:{s:02d}.{cs:02d}"


class SubtitleAgent:
    def __init__(self, cfg: Config, llm: LLM) -> None:
        self.cfg = cfg
        self.llm = llm

    def transcribe(self, video: Path) -> list[Seg]:
        from faster_whisper import WhisperModel  # 무거우므로 지연 import
        model_name = self.cfg.subtitle.get("whisper_model", "small")
        model = WhisperModel(model_name, device="auto", compute_type="int8")
        segments, _ = model.transcribe(str(video), vad_filter=True)
        return [Seg(start=s.start, end=s.end, src_text=s.text.strip())
                for s in segments if s.text.strip()]

    def translate(self, segs: list[Seg]) -> list[Seg]:
        """구간들을 한 번에 보내 일관된 일본어 자막으로 번역."""
        if not segs:
            return segs
        topic = self.cfg.channel.get("topic", "")
        lines = "\n".join(f"{i}: {s.src_text}" for i, s in enumerate(segs))
        prompt = (
            f"채널 주제: {topic}\n"
            "아래는 영상의 구간별 원문(자동 전사라 오타 가능)이다. "
            "각 줄을 일본어 자막으로 번역하라. 규칙:\n"
            "- 시청자 시선을 끌도록 임팩트 있고 구어적으로\n"
            "- 단, 채널 주제와 영상 내용에서 벗어나거나 없는 사실을 지어내지 말 것\n"
            "- 짧게 (한 구간당 자막 1줄, 너무 길면 핵심만)\n"
            "- 과한 낚시/허위/혐오 표현 금지\n\n"
            f"{lines}\n\n"
            '형식: {"translations": ["<0번 일본어>", "<1번>", ...]} (입력 줄 수와 동일하게)'
        )
        res = self.llm.json(prompt, max_tokens=2048)
        trans = res.get("translations", [])
        for i, s in enumerate(segs):
            s.ja_text = trans[i].strip() if i < len(trans) else s.src_text
        return segs

    def build_ass(self, segs: list[Seg], video_id: str) -> Path:
        st = self.cfg.subtitle
        e = self.cfg.editing
        w, h = e.get("target_width", 1080), e.get("target_height", 1920)
        header = (
            "[Script Info]\n"
            "ScriptType: v4.00+\n"
            f"PlayResX: {w}\nPlayResY: {h}\n"
            "WrapStyle: 2\n\n"
            "[V4+ Styles]\n"
            "Format: Name, Fontname, Fontsize, PrimaryColour, OutlineColour, "
            "BackColour, Bold, BorderStyle, Outline, Shadow, Alignment, "
            "MarginL, MarginR, MarginV\n"
            f"Style: Default,Noto Sans CJK JP,{st.get('font_size', 18) * 4},"
            f"{st.get('primary_color', '&H00FFFFFF')},"
            f"{st.get('outline_color', '&H00000000')},&H00000000,1,1,"
            f"{st.get('outline', 3)},1,2,40,40,180\n\n"
            "[Events]\n"
            "Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text\n"
        )
        events = []
        for s in segs:
            text = (s.ja_text or s.src_text).replace("\n", " ")
            events.append(
                f"Dialogue: 0,{_ts(s.start)},{_ts(s.end)},Default,,0,0,0,,{text}"
            )
        ass_path = PROCESSED_DIR / f"{video_id}.ass"
        ass_path.write_text(header + "\n".join(events) + "\n", encoding="utf-8")
        return ass_path

    def run(self, video: Path, video_id: str) -> tuple[Path, list[Seg]]:
        segs = self.transcribe(video)
        segs = self.translate(segs)
        ass = self.build_ass(segs, video_id)
        out = PROCESSED_DIR / f"{video_id}_subbed.mp4"
        ffmpeg.burn_subtitles(video, ass, out)
        return out, segs
