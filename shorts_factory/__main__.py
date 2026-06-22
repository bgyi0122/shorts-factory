"""CLI 진입점.

사용 예:
  python -m shorts_factory run --limit 3        # 전체 파이프라인
  python -m shorts_factory source               # 소싱만 (후보 미리보기)
"""

from __future__ import annotations

import argparse

from rich.console import Console
from rich.table import Table

from .config import load_config
from .llm import LLM
from .agents.sourcing import SourcingAgent
from .pipeline import Pipeline

console = Console()


def cmd_run(args: argparse.Namespace) -> None:
    Pipeline(load_config(args.config)).run(limit=args.limit)


def cmd_source(args: argparse.Namespace) -> None:
    cfg = load_config(args.config)
    llm = LLM(cfg.anthropic_api_key, model=cfg.llm.get("model", "claude-sonnet-4-6"))
    cands = SourcingAgent(cfg, llm).run()
    table = Table(title="소싱 후보 (CC, 점수순)")
    for col in ("점수", "길이", "제목", "채널", "사유"):
        table.add_column(col, overflow="fold")
    for c in cands:
        table.add_row(str(c.score), f"{c.duration:.0f}s", c.title, c.channel, c.reason)
    console.print(table)


def main() -> None:
    p = argparse.ArgumentParser(prog="shorts_factory")
    p.add_argument("--config", default=None, help="config.yaml 경로")
    sub = p.add_subparsers(dest="cmd", required=True)

    pr = sub.add_parser("run", help="전체 파이프라인 실행")
    pr.add_argument("--limit", type=int, default=3, help="처리할 영상 수")
    pr.set_defaults(func=cmd_run)

    ps = sub.add_parser("source", help="소싱 후보만 미리보기")
    ps.set_defaults(func=cmd_source)

    args = p.parse_args()
    args.func(args)


if __name__ == "__main__":
    main()
