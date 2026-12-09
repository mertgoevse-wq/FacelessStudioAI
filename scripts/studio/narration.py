"""Editable narrator script and local narration.

A local neural voice (Piper) is used when one is installed under
``models/voice``; Windows SAPI stays the fallback. Both paths run on this
machine, never through a paid provider, and both enter the normal media
import as a WAV file.
"""

from __future__ import annotations

import logging
import os
import re
from contextlib import suppress
from pathlib import Path
from typing import Any

from studio import chatterbox_voice, voice_polish
from studio import voice as speech

LOGGER = logging.getLogger(__name__)

MAX_NARRATION_CHARS = 4000
DEFAULT_RATE = speech.DEFAULT_RATE
SAPI_PREFIX = "sapi:"

_MARKDOWN = re.compile(r"[*_`]+")
#: Headers and blockquotes only at line start; "C#" keeps its hash.
_HEADING = re.compile(r"^[ \t]*(?:#{1,6}[ \t]+|>[ \t]?)", re.MULTILINE)
_BULLETS = re.compile(r"^\s*(?:[-+•]|\d{1,2}[.)])\s+", re.MULTILINE)
#: Section labels ("Voiceover (12 words):", "Title card:") are not spoken.
_LABEL = re.compile(
    r"(?:^|(?<=[.!?])\s+)[ \t]*(?:opening hook|closing|voice[- ]?over|vo|"
    r"narration|narrator|hook|intro|outro|title card|title|on[- ]screen text|"
    r"scene|shot|sprecher(?:in)?|erzähler(?:in)?|titel|szene|kapitel|abschnitt|"
    r"einblendung)\b[^\n:]{0,48}:\s*",
    re.IGNORECASE | re.MULTILINE,
)
# Only ranges are stripped: a lone clock time can be part of the story.
_TIMECODE = re.compile(
    r"\[?\s*\(?\b\d{1,2}:\d{2}\s*[-–—]\s*\d{1,2}:\d{2}\)?\s*\]?\s*[-–—]?\s*"
)
_CONTROL = re.compile(r"[\x00-\x08\x0b\x0c\x0e-\x1f\ud800-\udfff]")
#: Uppercase speaker labels that lost their colon with an inline timecode.
_LEADING_LABEL = re.compile(
    r"^[ \t]*(?:NARRATOR|VOICEOVER|VO|NARRATION|SPRECHER|ERZÄHLER|TITEL|SZENE)\b[ \t]*:?[ \t]*",
    re.MULTILINE,
)
_TIME_RANGE = r"\d{1,2}:\d{2}(?:[.,]\d+)?[ \t]*[-–—][ \t]*\d{1,2}:\d{2}(?:[.,]\d+)?"
_SECTION_START = rf"^[ \t]*(?:{_TIME_RANGE}[ \t]*(?:[-–—][ \t]*)?)?"
_TIME_HEADING = re.compile(rf"^[ \t]*{_TIME_RANGE}[ \t]*$", re.MULTILINE)
_VOICEOVER = re.compile(
    _SECTION_START + r"(?:voice[- ]?over|narration|narrator|vo|sprecher(?:in)?|erzähler(?:in)?)\b[^\n:]{0,60}:[ \t]*",
    re.IGNORECASE | re.MULTILINE,
)
_INLINE_SPEECH = re.compile(
    r"""\b(?:voice[- ]?over|narration|narrator|vo|sprecher(?:in)?|erzähler(?:in)?)[ \t]*:\s*"""
    r"""(?:"([^"\n]+)"|“([^”\n]+)”|„([^“\n]+)“)""",
    re.IGNORECASE,
)
_NEXT_SECTION = re.compile(
    _SECTION_START + r"(?:natural sound|sound design|music|title card|on[- ]screen text|"
    r"visuals?|bild|shots?|camera|kamera|scene|szene)\b[^\n:]{0,60}:",
    re.IGNORECASE | re.MULTILINE,
)

#: A script is German or English often enough that the default voice should
#: follow it. Scores below the threshold keep the first installed voice.
_GERMAN = {
    "der", "die", "das", "und", "nicht", "ist", "ein", "eine", "einen", "einem",
    "einer", "mit", "für", "auf", "sich", "dem", "den", "wir", "ich", "du", "er",
    "sie", "es", "zu", "im", "am", "von", "wie", "aber", "auch", "nur", "mehr",
    "wird", "sind", "hat", "haben", "kein", "keine", "über", "unter", "vor",
    "nach", "bei", "aus", "durch", "gegen", "ohne", "um", "zum", "zur", "des",
    "dass", "wenn", "weil", "noch", "schon", "jetzt", "hier", "dort", "wasser",
    "licht", "nacht", "stadt", "mensch", "zeit", "welt", "tag", "jahr",
}
_ENGLISH = {
    "the", "and", "with", "that", "this", "from", "into", "over", "under",
    "water", "light", "night", "city", "you", "your", "are", "was", "were",
    "have", "has", "had", "not", "but", "for", "they", "them", "their",
    "there", "here", "what", "when", "where", "who", "how", "will", "would",
    "could", "should", "about", "after", "before", "because", "while", "still",
    "only", "more", "than", "then", "just", "like", "its", "people", "time",
    "world", "day", "year", "life",
}


class NarrationError(RuntimeError):
    """Local speech synthesis did not produce a usable audio file."""


def clean_script(text: str, limit: int = MAX_NARRATION_CHARS) -> str:
    """Turn a model script into plain spoken text without losing its wording."""
    text = _CONTROL.sub("", text.replace("\ufffd", ""))
    text = _HEADING.sub("", text)
    text = _MARKDOWN.sub("", text)
    text = _BULLETS.sub("", text)
    # Remove timecodes before labels: a label must not stop inside "00:00".
    text = _TIMECODE.sub(" ", text)
    text = _LABEL.sub(" ", text)
    text = _LEADING_LABEL.sub("", text)
    text = re.sub(r"^[ \t]*:[ \t]*", "", text, flags=re.MULTILINE)
    text = re.sub(r"[ \t]+", " ", text)
    text = re.sub(r"^[ \t]+", "", text, flags=re.MULTILINE)
    text = re.sub(r"[ \t]+(\n|$)", r"\1", text)
    text = re.sub(r"\n{3,}", "\n\n", text)
    return text.strip()[:limit].strip()


def _voiceover_section(text: str) -> str:
    """Prefer the labeled voiceover over shot directions and section labels."""
    text = _MARKDOWN.sub("", text)
    entries = list(_VOICEOVER.finditer(text))
    sections = []
    for index, match in enumerate(entries):
        end = entries[index + 1].start() if index + 1 < len(entries) else len(text)
        tail = text[match.end():end]
        stops = [item.start() for pattern in (_NEXT_SECTION, _TIME_HEADING) if (item := pattern.search(tail))]
        sections.append(tail[:min(stops, default=len(tail))].strip())
    return "\n".join(section for section in sections if section)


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
    inline = "\n".join(next(value for value in match.groups() if value is not None)
                       for match in _INLINE_SPEECH.finditer(writer["text"]))
    if inline:
        return clean_script(inline)
    return clean_script(writer["text"])


def detect_language(text: str) -> str:
    """Return ``de`` or ``en`` when the text clearly uses one of them."""
    words = re.findall(r"[a-zäöüß']+", text.lower())
    if not words:
        return ""
    german = sum(word in _GERMAN for word in words) + 2 * sum(
        char in "äöüß" for char in text.lower()
    )
    english = sum(word in _ENGLISH for word in words)
    if german >= 2 and german > english:
        return "de"
    if english >= 2 and english > german:
        return "en"
    return ""


def _sapi_voices() -> list[dict[str, str]]:
    """List installed Windows SAPI voices for the narrator selector."""
    import pyttsx3

    com = None
    try:
        with suppress(ImportError):
            import pythoncom

            pythoncom.CoInitialize()
            com = pythoncom
        engine = pyttsx3.init()
        try:
            voices = []
            for item in engine.getProperty("voices"):
                if not isinstance(item.id, str) or len(item.id) > 120:
                    continue
                language = ""
                for raw in getattr(item, "languages", None) or []:
                    language = raw.decode("utf-8", "ignore") if isinstance(raw, bytes) else str(raw)
                    break
                voices.append({
                    "id": f"{SAPI_PREFIX}{item.id}",
                    "name": f"{item.name} · SAPI",
                    "engine": "sapi",
                    "language": language.replace("_", "-"),
                })
            return voices
        finally:
            engine.stop()
    except Exception as error:
        raise NarrationError("Windows speech voices are unavailable.") from error
    finally:
        if com is not None:
            with suppress(Exception):
                com.CoUninitialize()


def available_voices() -> list[dict[str, str]]:
    """Neural voices first, then the installed Windows SAPI voices."""
    voices = []
    if chatterbox_voice.engine_available():
        voices.append(chatterbox_voice.voice())
    voices.extend(
        {"id": info.id, "name": info.label, "engine": "piper", "language": info.language}
        for info in speech.installed()
    )
    try:
        voices.extend(_sapi_voices())
    except NarrationError:
        if not voices:
            raise
    return voices


def _sapi_id(voice_id: str | None) -> str | None:
    """Strip the ``sapi:`` prefix; leave other ids untouched."""
    if not voice_id:
        return None
    return voice_id.removeprefix(SAPI_PREFIX)


def _sapi_voice_for(text: str) -> str | None:
    """A language-matched Windows voice, used for selection and fallback."""
    language = detect_language(text)
    try:
        voices = _sapi_voices()
    except NarrationError:
        return None
    match = next(
        (
            item for item in voices
            if language and item["language"].lower().replace("_", "-").startswith(language)
        ),
        None,
    )
    return (match or voices[0])["id"] if voices else None


def default_voice(text: str = "") -> str | None:
    """Pick the best installed voice for the script's language."""
    language = detect_language(text)
    # The installed base Chatterbox voice is English; do not route a German
    # advert to it just because the package happens to be present.
    if chatterbox_voice.engine_available() and language in {"", "en"}:
        return chatterbox_voice.VOICE_ID
    installed = speech.installed()
    if installed:
        match = next((item for item in installed if language and item.language == language), None)
        if match is not None:
            return match.id
        if language:
            sapi = _sapi_voice_for(text)
            if sapi is not None:
                return sapi
        return installed[0].id
    return _sapi_voice_for(text)


def _sapi_synthesize(text: str, output: str | Path, *, voice: str | None, rate: int) -> None:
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
            engine.save_to_file(text, str(output))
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


VOICE_POLISH_ENV = "FACELESS_VOICE_POLISH"


def voice_polish_enabled() -> bool:
    value = os.environ.get(VOICE_POLISH_ENV, "1").strip().lower()
    return value not in {"0", "false", "no", "off"}


def _polish(target: Path) -> None:
    """Apply the warm-room step; never lose a usable dry take."""
    if not voice_polish_enabled():
        return
    try:
        if not voice_polish.polish_in_place(target):
            LOGGER.warning("Voice polish skipped; using the dry narration take.")
    except Exception as error:  # noqa: BLE001 - the dry take is the fallback
        LOGGER.warning("Voice polish failed; using the dry narration take: %s", error)


def synthesize(
    text: str,
    output: str | Path,
    *,
    voice: str | None = None,
    rate: int = DEFAULT_RATE,
) -> str:
    """Render ``text`` locally and return the engine that spoke (piper or sapi).

    Raises ``NarrationError`` with a secret-free reason when no engine is
    installed, a requested neural voice is missing, or no audio was produced.
    Never calls a network model.
    """
    script = clean_script(text)
    if len(script) < 3:
        raise NarrationError("The narrator script is empty.")
    chosen = (voice or default_voice(script) or "").strip()
    target = Path(output)
    engine = "sapi"
    if chosen.startswith(chatterbox_voice.PREFIX):
        try:
            chatterbox_voice.synthesize(
                script, target, rate=rate, language=detect_language(script) or "en",
            )
            speech.master_in_place(target)
            engine = "chatterbox"
        except chatterbox_voice.ChatterboxError as error:
            if voice:
                raise NarrationError(str(error)) from error
            LOGGER.warning("Chatterbox narration failed; using Piper or SAPI: %s", error)
            installed = speech.installed()
            chosen = installed[0].id if installed else ""
    if engine == "sapi" and chosen.startswith(speech.VOICE_PREFIX):
        try:
            speech.synthesize(script, target, voice_id=chosen, rate=rate)
            engine = "piper"
        except speech.VoiceError as error:
            if voice:
                raise NarrationError(str(error)) from error
            LOGGER.warning("Automatic neural narration failed; using SAPI: %s", error)
    if engine == "sapi":
        if chosen.startswith(speech.VOICE_PREFIX):
            # A failed neural voice must never be handed to SAPI as an id.
            sapi_voice = _sapi_id(_sapi_voice_for(script))
        elif chosen.startswith(SAPI_PREFIX):
            sapi_voice = _sapi_id(chosen)
        else:
            sapi_voice = chosen or _sapi_id(_sapi_voice_for(script))
        _sapi_synthesize(script, target, voice=sapi_voice, rate=rate)
        speech.master_in_place(target)
    _polish(target)
    if not target.is_file() or target.stat().st_size <= 1024:
        raise NarrationError("Local narration produced no usable audio on this machine.")
    return engine
