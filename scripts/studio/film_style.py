"""MCSLA shot prompts and style locks for the local film engines.

The structure follows the MCSLA formula (Model, Camera, Subject, Look, Action)
documented by O-Side Media's Higgsfield prompt skill. The look presets come
from the MIT-licensed Higgsfield faceless-video style guidance and are shared
by the code-film renderer, ComfyUI LTX-Video and Wan2.1, so one production
reads as one film instead of a stack of unrelated clips.

Prompts stay concrete and short: subject, one camera move, one look, one
action, under roughly 200 tokens. Negative constraints are sent separately to
models that accept them and are phrased positively inside the prompt.
"""

from __future__ import annotations

import json
import re
from dataclasses import dataclass
from pathlib import Path
from typing import Any

MAX_PROMPT_CHARS = 1400
MAX_SUBJECT_CHARS = 260
MAX_ACTION_CHARS = 220

#: The same order the code-film renderer knows. Keep keys stable: they are
#: stored in production runs and accepted by the API.
LOOKS: dict[str, dict[str, Any]] = json.loads(
    Path(__file__).with_name("film_looks.json").read_text(encoding="utf-8")
)

DEFAULT_LOOK = "paper-diorama"
#: Kept as ``str`` so adding a look only changes film_looks.json. Callers use
#: ``require`` or ``look``; the API validates against the loaded keys.
LookKey = str

#: Names that must never appear in on-screen copy. The QC module uses the same
#: list; keeping it here makes the prompt and the audit agree.
SLOP_PHRASES = (
    "unlock your", "unleash", "game-changer", "game changer", "revolutionary",
    "ai-powered", "cutting-edge", "in today's fast-paced", "dive into",
    "elevate your", "take it to the next level", "seamless experience",
    "effortless", "transform your", "supercharge", "harness the power",
    "trusted by 10,000", "trusted by thousands", "limitless potential",
)

_LEADING_LABEL = re.compile(
    r"^\s*(?:shot|szene|einstellung|scene)\s*\d{1,2}\s*[:\-–—.]?\s*",
    re.IGNORECASE,
)
_CLOCK = r"\b\d{1,2}:\d{2}(?::\d{2})?(?:[.,]\d+)?\b"
_TIMECODE = re.compile(_CLOCK)
_TIMECODE_PREFIX = re.compile(
    rf"^\s*{_CLOCK}\s*[-–—]\s*{_CLOCK}"
    r"(?:\s*\(\d+(?:[.,]\d+)?\s*s(?:\s*,\s*\d+\s+frames?)?\))?\s*[:–—-]?\s*",
    re.IGNORECASE,
)
_SECONDS = re.compile(
    r"\b\d{1,2}(?:[.,]\d+)?\s*(?:seconds?|sekunden?|secs?|s)\b",
    re.IGNORECASE,
)
_MARKUP = re.compile(r"[*_`#>]+")
_SENTENCE = re.compile(r"(?<=[.!?])\s+")


def look(key: str | None) -> dict[str, Any]:
    return LOOKS.get((key or "").strip(), LOOKS[DEFAULT_LOOK])


def require(key: str) -> dict[str, Any]:
    """Return a look or reject an unknown key instead of silently falling back."""
    value = (key or "").strip()
    if value not in LOOKS:
        raise ValueError(f"Unknown film look: {value or '(empty)'}.")
    return LOOKS[value]


def catalog() -> list[dict[str, Any]]:
    return [
        {
            "key": key,
            "label": value["label"],
            "summary": value["summary"],
            "palette": list(value["palette"]),
        }
        for key, value in LOOKS.items()
    ]


def aspect_label(width: int, height: int) -> str:
    if height > width:
        return "vertical 9:16 composition"
    if width > height:
        return "horizontal 16:9 composition"
    return "square 1:1 composition"


def clean_shot(text: str) -> str:
    """Remove production labels, timecodes and markup from a shot line."""
    value = _MARKUP.sub("", text or "")
    value = _LEADING_LABEL.sub("", value)
    value = _TIMECODE_PREFIX.sub("", value)
    value = _TIMECODE.sub("", value)
    value = _SECONDS.sub("", value)
    value = " ".join(value.split()).strip(" -–—:;,")
    value = re.sub(r"\s+([.!?])", r"\1", value)
    return re.sub(r"([.!?])(?:\s*[.!?])+", r"\1", value)


def _split_subject_action(text: str) -> tuple[str, str]:
    parts = [
        part.strip() for part in _SENTENCE.split(text) if part.strip(" .!?")
    ]
    subject = parts[0] if parts else text
    action = " ".join(parts[1:]) if len(parts) > 1 else ""
    if len(subject) > MAX_SUBJECT_CHARS:
        subject = subject[: MAX_SUBJECT_CHARS - 1].rstrip(" ,;") + "…"
    if len(action) > MAX_ACTION_CHARS:
        action = action[: MAX_ACTION_CHARS - 1].rstrip(" ,;") + "…"
    if not action:
        action = (
            "One continuous take. The subject holds a readable silhouette while "
            "light and texture shift around it."
        )
    return subject, action


def _lens_for(index: int) -> tuple[str, str]:
    # Shot size rotation keeps a sequence from repeating the same framing.
    sizes = (
        ("wide establishing shot", "28 mm"),
        ("medium shot", "40 mm"),
        ("close-up", "65 mm"),
        ("low-angle medium shot", "35 mm"),
        ("profile medium close-up", "50 mm"),
    )
    return sizes[(max(index, 1) - 1) % len(sizes)]


@dataclass(frozen=True)
class PromptSpec:
    model: str
    camera: str
    subject: str
    look: str
    action: str
    text: str
    negative: str
    aspect: str
    look_key: str

    def as_dict(self) -> dict[str, str]:
        return {
            "model": self.model,
            "camera": self.camera,
            "subject": self.subject,
            "look": self.look,
            "action": self.action,
            "text": self.text,
            "negative": self.negative,
            "aspect": self.aspect,
            "look_key": self.look_key,
        }


def compile_prompt(
    *,
    shot: str,
    index: int = 1,
    total: int = 1,
    width: int = 1080,
    height: int = 1920,
    look_key: str | None = None,
    model: str = "local video model",
) -> PromptSpec:
    """Build one MCSLA prompt with a locked look for a whole production."""
    style = look(look_key)
    subject_text, action_text = _split_subject_action(clean_shot(shot))
    if not subject_text:
        subject_text = "An abstract paper set, held in a single readable composition."
    size, lens = _lens_for(index)
    move = style["camera"][(max(index, 1) - 1) % len(style["camera"])]
    aspect = aspect_label(width, height)
    camera = (
        f"{size}, {lens} lens at f/3.2, eye level, slow {move}; "
        f"one move only, natural parallax"
    )
    look_text = (
        f"{style['texture']}; {style['lighting']}; {style['grade']}; {aspect}"
    )
    body = (
        f"Model: {model}. "
        f"Camera: {camera}. "
        f"Subject: {subject_text.rstrip('. ')}. "
        f"Look: {style['label']}, {look_text}. "
        f"Action: {action_text.rstrip()}"
    )
    if total > 1:
        body += f" Shot {index} of {total}; keep the same palette and set."
    body = body.rstrip()
    if not body.endswith((".", "!", "?")):
        body += "."
    text = body[:MAX_PROMPT_CHARS].strip()
    return PromptSpec(
        model=model,
        camera=camera,
        subject=subject_text,
        look=look_text,
        action=action_text,
        text=text,
        negative=str(style["negative"]),
        aspect=aspect,
        look_key=look_key if look_key in LOOKS else DEFAULT_LOOK,
    )


def shot_prompts(
    shots: list[str],
    *,
    width: int,
    height: int,
    look_key: str | None = None,
    model: str = "local video model",
) -> list[PromptSpec]:
    return [
        compile_prompt(
            shot=text, index=index, total=len(shots), width=width, height=height,
            look_key=look_key, model=model,
        )
        for index, text in enumerate(shots, 1)
    ]
