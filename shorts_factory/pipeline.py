"""오케스트레이터 — 소싱→다운로드→편집→자막→메타→검수 순서로 실행."""

from __future__ import annotations

from pathlib import Path

from rich.console import Console

from .config import Config, RAW_DIR, load_config
from .llm import LLM
from .agents.sourcing import SourcingAgent, Candidate
from .agents.editing import EditingAgent
from .agents.subtitle import SubtitleAgent
from .agents.metadata import MetadataAgent
from .agents.review import ReviewAgent
from .utils.download import download_video

console = Console()


class Pipeline:
    def __init__(self, cfg: Config) -> None:
        self.cfg = cfg
        self.llm = LLM(cfg.anthropic_api_key, model=cfg.llm.get("model", "claude-sonnet-4-6"))
        self.sourcing = SourcingAgent(cfg, self.llm)
        self.editing = EditingAgent(cfg)
        self.subtitle = SubtitleAgent(cfg, self.llm)
        self.metadata = MetadataAgent(cfg, self.llm)
        self.review = ReviewAgent(cfg)

    def process_one(self, cand: Candidate) -> Path:
        console.print(f"[cyan]▶ 처리:[/] {cand.title}  (점수 {cand.score}, {cand.license})")

        console.print("  [dim]· 다운로드[/]")
        raw = download_video(cand.url, RAW_DIR, cand.video_id)

        console.print("  [dim]· 편집(9:16)[/]")
        vertical = self.editing.run(raw, cand.video_id)

        console.print("  [dim]· 자막(전사·일본어 번역·굽기)[/]")
        subbed, segs = self.subtitle.run(vertical, cand.video_id)

        console.print("  [dim]· 메타데이터[/]")
        ja_sample = " / ".join(s.ja_text for s in segs[:5])
        meta = self.metadata.run(cand.title, ja_sample, cand.url)

        console.print("  [dim]· 검수 패키지[/]")
        ass = vertical.parent / f"{cand.video_id}.ass"
        out_dir = self.review.run(cand, subbed, ass, meta, segs)
        console.print(f"  [green]✓ 완료:[/] {out_dir}")
        return out_dir

    def run(self, limit: int = 3) -> list[Path]:
        console.print("[bold]== 소싱 (CC 영상 검색·점수화) ==[/]")
        cands = self.sourcing.run()
        if not cands:
            console.print("[yellow]적합한 CC 후보가 없습니다. config 의 queries/min_score 조정.[/]")
            return []
        console.print(f"후보 {len(cands)}개 통과. 상위 {min(limit, len(cands))}개 처리.")
        results = []
        for cand in cands[:limit]:
            try:
                results.append(self.process_one(cand))
            except Exception as e:
                console.print(f"[red]✗ 실패 ({cand.video_id}): {e}[/]")
        console.print(f"\n[bold green]검수 대기 {len(results)}건[/] → data/review/ 확인 후 승인")
        return results


def run_pipeline(config_path: str | None = None, limit: int = 3) -> list[Path]:
    return Pipeline(load_config(config_path)).run(limit=limit)
