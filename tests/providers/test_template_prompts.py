"""Prompt gallery and template parameter contract."""

from __future__ import annotations

import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
PROMPT_FILE = ROOT / "artifacts" / "templates" / "prompts.json"
TEMPLATE_FILE = ROOT / "artifacts" / "templates" / "templates.json"


def _load(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def test_every_prompt_placeholder_is_a_declared_template_parameter():
    templates = {
        item["template_id"]: item
        for item in _load(TEMPLATE_FILE)["templates"]
    }
    prompts = _load(PROMPT_FILE)["templates"]

    assert {item["template_id"] for item in prompts} == set(templates)
    for prompt in prompts:
        template = templates[prompt["template_id"]]
        placeholders = set(re.findall(r"\{([a-z_]+)\}", prompt["prompt"]))
        assert placeholders == set(prompt["variables"]), prompt["template_id"]
        assert placeholders == set(template["parameters"]), prompt["template_id"]
