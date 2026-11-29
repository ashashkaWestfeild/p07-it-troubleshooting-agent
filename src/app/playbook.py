"""Loader for data/playbook.yaml, the fixed list of approved fixes."""
from functools import lru_cache

import yaml
from pydantic import BaseModel, Field

from app import config
from app.models import Category


class Fix(BaseModel):
    id: str
    title: str
    steps: str
    findings: list[str] = Field(default_factory=list)
    aliases: list[str] = Field(default_factory=list)


class CategoryPlaybook(BaseModel):
    check_tool: str
    target_label: str
    fixes: list[Fix]


@lru_cache
def load_playbook() -> dict[Category, CategoryPlaybook]:
    raw = yaml.safe_load((config.DATA_DIR / "playbook.yaml").read_text(encoding="utf-8"))
    return {Category(name): CategoryPlaybook(**body) for name, body in raw.items()}
