"""설정 로딩 — config.yaml + .env 를 합쳐서 하나의 객체로 제공."""

from __future__ import annotations

import os
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import yaml
from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = ROOT / "data"
RAW_DIR = DATA_DIR / "raw"
PROCESSED_DIR = DATA_DIR / "processed"
REVIEW_DIR = DATA_DIR / "review"


@dataclass
class Config:
    raw: dict[str, Any] = field(default_factory=dict)

    # secrets
    anthropic_api_key: str = ""
    youtube_api_key: str = ""

    def section(self, name: str) -> dict[str, Any]:
        return self.raw.get(name, {})

    @property
    def channel(self) -> dict[str, Any]:
        return self.section("channel")

    @property
    def sourcing(self) -> dict[str, Any]:
        return self.section("sourcing")

    @property
    def editing(self) -> dict[str, Any]:
        return self.section("editing")

    @property
    def subtitle(self) -> dict[str, Any]:
        return self.section("subtitle")

    @property
    def llm(self) -> dict[str, Any]:
        return self.section("llm")

    @property
    def review(self) -> dict[str, Any]:
        return self.section("review")


def load_config(config_path: str | Path | None = None) -> Config:
    load_dotenv(ROOT / ".env")
    path = Path(config_path) if config_path else ROOT / "config.yaml"
    raw = yaml.safe_load(path.read_text(encoding="utf-8")) if path.exists() else {}

    for d in (RAW_DIR, PROCESSED_DIR, REVIEW_DIR):
        d.mkdir(parents=True, exist_ok=True)

    return Config(
        raw=raw,
        anthropic_api_key=os.getenv("ANTHROPIC_API_KEY", ""),
        youtube_api_key=os.getenv("YOUTUBE_API_KEY", ""),
    )
