"""Editable narrator script and local Windows SAPI narration.

The Studio reuses the same optional pyttsx3/SAPI path as
``scripts/production/render.py``: speech is synthesized on this machine, never
through a paid provider, and the resulting WAV enters the normal media import.
"""

from __future__ import annotations

import re
from contextlib import suppress
from pathlib import Path
from typing import Any

MAX_NARRATION_CHARS = 4000
DEFAULT_RATE = 155

_MARKDOWN = re.compile(r"[*_`#>]+")
_BULLETS = re.compile(r"^\s*(?:[-+•]|\d{1,2}[.)])\s+", re.MULTILINE)
#: Section labels ("Voiceover (12 words):", "Title card:") are not spoken.
_LABEL = re.compile(
    r"^\s*(?:opening hook|closing|voice[- ]?over|vo|narration|narrator|hook|intro|outro|"
    r"title card|title|on[- ]screen text|scene|shot)\b[^\n:]{0,48}:\s*",
    re.IGNORECASE | re.MULTILINE,
)
# Only ranges are stripped: a lone clock time can be part of the story.
_TIMECODE = re.compile(
    r"\[?\s*\(?\b\d{1,2}:\d{2}\s*[-–—]\s*\d{1,2}:\d{2}\)?\s*\]?\s*[-–—:]?\s*"
)
_CONTROL = re.compile(r"[\x00-\x08\x0b\x0c\x0e-\x1f\ud800-\udfff]")
_VOICEOVER = re.compile(
    r"^[ \t]*(?:voice[- ]?over|narration|narrator|vo)\b[^\n:]{0,60}:[ \t]*",
    re.IGNORECASE | re.MULTILINE,
)
_NEXT_SECTION = re.compile(
    r"^[ \t]*(?:natural sound|sound design|music|title card|on[- ]screen text|"
    r"visuals?|shots?|camera|scene)\b[^\n:]{0,60}:",
    re.IGNORECASE | re.MULTILINE,
)


class NarrationError(RuntimeError):
    """Local speech synthesis did not produce a usable audio file."""


def available_voices() -> list[dict[str, str]]:
    """List actual installed SAPI voices for the narrator selector."""
    import pyttsx3

    com = None
    try:
        with suppress(ImportError):
            import pythoncom

            pythoncom.CoInitialize()
            com = pythoncom
        engine = pyttsx3.init()
        try:
            return [
                {"id": voice.id, "name": voice.name}
                for voice in engine.getProperty("voices")
                if isinstance(voice.id, str) and len(voice.id) <= 120
            ]
        finally:
            engine.stop()
    except Exception as error:
        raise NarrationError("Windows speech voices are unavailable.") from error
    finally:
        if com is not None:
            com.CoUninitialize()


def clean_script(text: str, limit: int = MAX_NARRATION_CHARS) -> str:
    """Turn a model script into plain spoken text without losing its wording."""
    text = _CONTROL.sub("", text.replace("\ufffd", ""))
    text = text.replace("**", "").replace("__", "")
    text = _BULLETS.sub("", text)
    text = _LABEL.sub("", text)
    text = _TIMECODE.sub("", text)
    text = _MARKDOWN.sub("", text)
    text = re.sub(r"[ \t]+", " ", text)
    text = re.sub(r"[ \t]+(\n|$)", r"\1", text)
    text = re.sub(r"\n{3,}", "\n\n", text)
    return text.strip()[:limit].strip()


def _voiceover_section(text: str) -> str:
    """Prefer the labeled voiceover over shot directions and section labels."""
    match = _VOICEOVER.search(text)
    if match is None:
        return ""
    tail = text[match.end():]
    stop = _NEXT_SECTION.search(tail)
    if stop is not None:
        tail = tail[:stop.start()]
    return tail.strip()


def narrator_text(draft: dict[str, Any]) -> str:
    """Use the saved writer's voiceover as the editable narrator baseline."""
    writer = next(
        (item for item in draft.get("results") or [] if item.get("role") == "writer"),
        None,
    )
    if not isinstance(writer, dict) or not isinstance(writer.get("text"), str):
        return ""
    section = clean_script(_voiceover_section(writer["text"]))
    if len(section) >= 8:
        return section
    return clean_script(writer["text"])


def synthesize(
    text: str,
    output: str | Path,
    *,
    voice: str | None = None,
    rate: int = DEFAULT_RATE,
) -> None:
    """Render ``text`` to a local WAV through Windows SAPI via pyttsx3.

    Raises ``NarrationError`` with a secret-free reason when the optional
    engine is missing or does not produce audio. Never calls a network model.
    """
    script = clean_script(text)
    if len(script) < 3:
        raise NarrationError("The narrator script is empty.")
    try:
        import pyttsx3
    except ImportError as error:
        raise NarrationError("Windows SAPI narration is unavailable: pyttsx3 is not installed.") from error
    com: Any = None
    try:
        with suppress(ImportError):
            import pythoncom  # type: ignore[import-not-found]

            pythoncom.CoInitialize()
            com = pythoncom
        engine = pyttsx3.init()
        try:
            engine.setProperty("rate", max(80, min(int(rate), 320)))
            if voice:
                engine.setProperty("voice", voice)
            engine.save_to_file(script, str(output))
            engine.runAndWait()
        finally:
            with suppress(Exception):
                engine.stop()
    except NarrationError:
        raise
    except Exception as error:
        raise NarrationError(f"Windows SAPI narration failed ({type(error).__name__}).") from error
    finally:
        if com is not None:
            with suppress(Exception):
                com.CoUninitialize()
    target = Path(output)
    if not target.is_file() or target.stat().st_size <= 1024:
        raise NarrationError("Windows SAPI produced no usable audio on this machine.")
