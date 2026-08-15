"""Load role-stream knowledge packs (YAML rulebooks)."""
from pathlib import Path

import yaml

from .. import config

KNOWLEDGE_DIR = Path(__file__).resolve().parent.parent / "knowledge"


def load_rulebook(role_stream: str) -> dict:
    stream = (role_stream or "").strip().lower()
    if stream not in config.ROLE_STREAMS:
        raise ValueError(
            f"Unknown role stream: {role_stream!r}. Use one of {list(config.ROLE_STREAMS)}."
        )
    path = KNOWLEDGE_DIR / f"{stream}.yaml"
    with open(path, encoding="utf-8") as fh:
        data = yaml.safe_load(fh) or {}
    data["budget"] = config.ONE_PAGE_BUDGET
    return data
