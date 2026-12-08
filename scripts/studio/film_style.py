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

import re
from dataclasses import dataclass
from typing import Any, Literal

MAX_PROMPT_CHARS = 1400
MAX_SUBJECT_CHARS = 260
MAX_ACTION_CHARS = 220

#: The same order the code-film renderer knows. Keep keys stable: they are
#: stored in production runs and accepted by the API.
LOOKS: dict[str, dict[str, Any]] = {
    "paper-diorama": {
        "label": "Paper diorama",
        "summary": "Miniature cardboard sets, torn paper edges, warm directional light.",
        "palette": ("#e7d7bf", "#c9a97e", "#8d5f3f", "#5d7f74"),
        "lighting": "warm low sun raking across the set, soft paper shadows, cool ambient fill",
        "texture": "layered cardboard and aged paper, subtle fibre grain, torn edges",
        "camera": ("Dolly In", "Dolly Left", "Arc", "Crane Up", "Dolly Out"),
        "grade": "warm amber highlights, muted teal shadows, gentle filmic contrast",
        "negative": "flat lighting, plastic sheen, floating objects, text, watermark",
    },
    "editorial-collage": {
        "label": "Editorial collage",
        "summary": "Cream paper, halftone cutouts, one accent colour, hand-made diagrams.",
        "palette": ("#f6efe1", "#1d1a17", "#a8432f", "#6d7f92"),
        "lighting": "even north-window light, crisp paper shadows, one warm accent",
        "texture": "warm cream paper with fibre grain, monochrome halftone cutouts, rough edges",
        "camera": ("Dolly Right", "Dolly In", "Crane Down", "Dolly Left", "Arc"),
        "grade": "ink black, paper white, a single brick-red accent, soft contrast",
        "negative": "glossy render, neon glow, gradient background, text, watermark",
    },
    "felt-storybook": {
        "label": "Felt storybook",
        "summary": "Hand-made felt characters, muted jewel tones, warm storybook light.",
        "palette": ("#e8b9a0", "#d98e6a", "#8fa98c", "#e6d3a3"),
        "lighting": "warm practical key, deep atmospheric shadow, soft bounce fill",
        "texture": "felted wool, stitched seams, painted paper backdrops, shallow depth of field",
        "camera": ("Dolly In", "Arc", "Crane Up", "Dolly Out", "Dolly Left"),
        "grade": "muted jewel tones, warm highlights, gentle halation",
        "negative": "photoreal skin, hard CG edges, glossy plastic, text, watermark",
    },
    "noir-stage": {
        "label": "Noir stage",
        "summary": "Monochrome miniature city, hard side key, fog and one warm practical.",
        "palette": ("#b9bec4", "#6f767d", "#34383d", "#e2e4e6"),
        "lighting": "hard side key through fog, narrow rim light, one warm practical",
        "texture": "matte miniature buildings, wet asphalt, brushed metal, deep haze",
        "camera": ("Dolly Left", "Crane Up", "Dolly In", "Arc", "Dolly Out"),
        "grade": "silver monochrome, crushed blacks, one warm amber practical",
        "negative": "colourful neon, cartoon shapes, flat lighting, text, watermark",
    },
    "product-studio": {
        "label": "Product studio",
        "summary": "Matte pedestal, glass and metal, narrow rim lights, dark seamless set.",
        "palette": ("#d9d4c8", "#8c9298", "#3d464e", "#b4835a"),
        "lighting": "large soft key, two narrow rim lights, controlled specular highlights",
        "texture": "matte pedestal, brushed metal, thick glass, seamless charcoal background",
        "camera": ("Lazy Susan", "Dolly In", "Arc", "Dolly Right", "Dolly Out"),
        "grade": "neutral highlights, deep charcoal shadows, clean commercial contrast",
        "negative": "busy background, hard specular clipping, plastic look, text, watermark",
    },
}

DEFAULT_LOOK = "paper-diorama"
LookKey = Literal[
    "paper-diorama", "editorial-collage", "felt-storybook", "noir-stage", "product-studio",
]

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
_TIMECODE = re.compile(r"\b\d{1,2}:\d{2}(?::\d{2})?\b")
_SECONDS = re.compile(
    r"\b\d{1,2}(?:[.,]\d+)?\s*(?:seconds?|sekunden?|secs?|s)\b",
    re.IGNORECASE,
)
_MARKUP = re.compile(r"[*_`#>]+")
_SENTENCE = re.compile(r"(?<=[.!?])\s+")


def look(key: str | None) -> dict[str, Any]:
    return LOOKS.get((key or "").strip(), LOOKS[DEFAULT_LOOK])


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
    value = _LEADING_LABEL.sub("", text or "")
    value = _MARKUP.sub("", value)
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


def visual_language(look_key: str | None) -> dict[str, Any]:
    """The stable block returned to the UI and stored with a production."""
    style = look(look_key)
    return {
        "look": look_key if look_key in LOOKS else DEFAULT_LOOK,
        "label": style["label"],
        "summary": style["summary"],
        "palette": list(style["palette"]),
        "lighting": style["lighting"],
        "texture": style["texture"],
        "grade": style["grade"],
    }
