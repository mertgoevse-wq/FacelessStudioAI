"""Local neural narration voices, sentence pacing and broadcast mastering.

Piper models run on the CPU through onnxruntime with espeak-ng phonemes, so
German and English narration is synthesized on this machine and no provider
is called. Voice models live below ``models/voice`` (``FACELESS_VOICE_DIR``
overrides the folder) and are installed by ``studio.voice_setup``.

The Windows SAPI path in :mod:`studio.narration` stays available as a
fallback when no neural voice or package is installed.
"""

from __future__ import annotations

import json
import logging
import os
import re
import shutil
import subprocess
import sys
import tempfile
import threading
import wave
from collections import OrderedDict
from collections.abc import Iterable
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import numpy as np
from app_paths import is_frozen, resource_root

LOGGER = logging.getLogger(__name__)

VOICE_PREFIX = "piper:"
DEFAULT_RATE = 155
OUTPUT_RATE = 48000
RELEASE_URL = "https://github.com/k2-fsa/sherpa-onnx/releases/download/tts-models"

#: Curated Piper voices. ``rank`` orders the default: lower is better.
CATALOG: dict[str, dict[str, Any]] = {
    "de_DE-thorsten-medium": {
        "name": "Thorsten", "language": "de", "gender": "m", "rank": 1,
        "note": "ruhig und warm, 22 kHz",
    },
    "de_DE-thorsten-high": {
        "name": "Thorsten High", "language": "de", "gender": "m", "rank": 2,
        "note": "größtes deutsches Modell, 22 kHz",
    },
    "de_DE-thorsten_emotional-medium": {
        "name": "Thorsten Emotional", "language": "de", "gender": "m", "rank": 3,
        "note": "ausdrucksstark, mehrere Sprecher, 22 kHz",
    },
    "de_DE-eva_k-x_low": {
        "name": "Eva", "language": "de", "gender": "f", "rank": 4,
        "note": "weiblich, kompakt und schnell, 16 kHz",
    },
    "en_US-ljspeech-high": {
        "name": "LJSpeech", "language": "en", "gender": "f", "rank": 1,
        "note": "American English, public domain, 22 kHz",
    },
    "en_US-amy-medium": {
        "name": "Amy", "language": "en", "gender": "f", "rank": 2,
        "note": "American English, 22 kHz",
    },
    "en_GB-alan-medium": {
        "name": "Alan", "language": "en", "gender": "m", "rank": 3,
        "note": "British English, 22 kHz",
    },
}

_LANGUAGE_NAMES = {"de": "Deutsch", "en": "English"}
_GENDER_NAMES = {"m": "männlich", "f": "weiblich"}
_MAX_SENTENCE_CHARS = 360
_MAX_CACHED_VOICES = 2

#: Do not break after these abbreviations; "z. B." must stay one phrase.
_ABBREVIATIONS = {
    "z", "b", "d", "h", "u", "a", "sog", "bzw", "ca", "dr", "prof", "nr",
    "st", "abs", "vgl", "usw", "etc", "jan", "feb", "mrz", "apr", "jun",
    "jul", "aug", "sep", "okt", "nov", "dez", "mio", "mrd", "min", "max",
}
#: Split after terminal punctuation, even when a closing quote follows it.
_SENTENCE_SPLIT = re.compile(
    r"(?:(?<=[.!?…])|(?<=[.!?…][\"'»“”‘’)\]]))\s+"
)
_TERMINAL_PAUSE = {".": 360, "?": 430, "!": 400, "…": 520, ":": 300, ";": 280, ",": 170}
#: A number followed by one of these is an ordinal, not a sentence end.
_ORDINAL_HEADS = {
    "januar", "februar", "märz", "april", "mai", "juni", "juli", "august",
    "september", "oktober", "november", "dezember", "montag", "dienstag",
    "mittwoch", "donnerstag", "freitag", "samstag", "sonntag", "tag", "tage",
    "tagen", "uhr",
}
_PRE_CHAIN = (
    "highpass=f=75,deesser=i=0.35,"
    "acompressor=threshold=-20dB:ratio=2.5:attack=6:release=160"
)

#: Small deterministic tempo changes keep a long read from sounding metronomic.
_TEMPO_PATTERN = (1.0, 1.014, 0.988, 1.006, 1.002, 0.994)

_VOICES: OrderedDict[Path, Any] = OrderedDict()
_LOCKS: dict[Path, threading.Lock] = {}
_CACHE_LOCK = threading.Lock()


class VoiceError(RuntimeError):
    """A neural voice is missing or produced no usable audio."""


@dataclass(frozen=True)
class VoiceInfo:
    key: str
    path: Path
    name: str
    language: str
    gender: str
    speakers: int
    sample_rate: int
    rank: int = 50

    @property
    def id(self) -> str:
        return f"{VOICE_PREFIX}{self.key}"

    @property
    def label(self) -> str:
        language = _LANGUAGE_NAMES.get(self.language, self.language.upper() or "Neural")
        gender = _GENDER_NAMES.get(self.gender)
        detail = f"{gender}, neural" if gender else "neural"
        return f"{self.name} · {language} ({detail})"


def voice_root() -> Path:
    """Folder that holds one directory per installed Piper voice.

    In a frozen onefile build the repository layout is not available, so the
    portable EXE reads ``models/voice`` next to the executable.
    """
    override = os.environ.get("FACELESS_VOICE_DIR", "").strip()
    if override:
        return Path(override).expanduser()
    if is_frozen():
        return Path(sys.executable).resolve().parent / "models" / "voice"
    return resource_root() / "models" / "voice"


def engine_available() -> bool:
    """True when the neural engine can actually be imported."""
    try:
        import piper_tts  # noqa: F401 - presence is the capability check
    except Exception:  # noqa: BLE001 - a broken native library must not break SAPI
        return False
    return True


def model_url(key: str) -> str:
    return f"{RELEASE_URL}/vits-piper-{key}.tar.bz2"


def _read_info(folder: Path) -> VoiceInfo | None:
    model = next(iter(sorted(folder.glob("*.onnx"))), None)
    if model is None:
        return None
    config_path = model.with_suffix(model.suffix + ".json")
    data = json.loads(config_path.read_text(encoding="utf-8"))
    key = folder.name.removeprefix("vits-piper-")
    catalog = CATALOG.get(key, {})
    language = (
        (data.get("language") or {}).get("family")
        or (data.get("espeak") or {}).get("voice")
        or ""
    )
    return VoiceInfo(
        key=key,
        path=model,
        name=str(catalog.get("name") or data.get("dataset") or key),
        language=str(language),
        gender=str(catalog.get("gender", "")),
        speakers=int(data.get("num_speakers") or 1),
        sample_rate=int((data.get("audio") or {}).get("sample_rate") or 0),
        rank=int(catalog.get("rank", 50)),
    )


def installed() -> list[VoiceInfo]:
    """Installed neural voices, German first, then by key."""
    if not engine_available():
        return []
    root = voice_root()
    if not root.is_dir():
        return []
    voices = []
    for folder in sorted(root.iterdir()):
        if not folder.is_dir():
            continue
        try:
            info = _read_info(folder)
        except (OSError, ValueError):
            LOGGER.warning("Ignoring incomplete voice folder %s", folder.name)
            continue
        if info is not None:
            voices.append(info)
    voices.sort(key=lambda item: (item.language != "de", item.rank, item.key))
    return voices


def find(voice_id: str) -> VoiceInfo:
    key = voice_id.removeprefix(VOICE_PREFIX)
    for info in installed():
        if key in {info.key, info.path.name, info.path.stem}:
            return info
    raise VoiceError(
        f"Neural voice '{key[:60]}' is not installed. "
        "Run python -m studio.voice_setup --list to see available downloads."
    )


def _load_voice(info: VoiceInfo) -> Any:
    with _CACHE_LOCK:
        cached = _VOICES.get(info.path)
        if cached is not None:
            _VOICES.move_to_end(info.path)
            return cached
    try:
        from piper_tts import PiperVoice
    except ImportError as error:
        raise VoiceError(
            "Neural narration needs the piper-tts package. Install requirements-voice.txt."
        ) from error
    try:
        engine = PiperVoice.load(str(info.path))
    except Exception as error:
        raise VoiceError(f"The neural voice could not be loaded ({type(error).__name__}).") from error
    with _CACHE_LOCK:
        _VOICES[info.path] = engine
        _VOICES.move_to_end(info.path)
        while len(_VOICES) > _MAX_CACHED_VOICES:
            _VOICES.popitem(last=False)
    return engine


def _voice_lock(path: Path) -> threading.Lock:
    with _CACHE_LOCK:
        return _LOCKS.setdefault(path, threading.Lock())


def _ends_with_abbreviation(chunk: str) -> bool:
    tail = chunk.rstrip().rsplit(" ", 1)[-1].strip("\"'»“”‘’()[]").lower()
    if not tail.endswith("."):
        return False
    word = tail.rstrip(".").strip(".")
    return word in _ABBREVIATIONS or (len(word) == 1 and word.isalpha())


def _continues_sentence(previous: str, following: str) -> bool:
    """True when a split would break an abbreviation, date or ordinal."""
    if _ends_with_abbreviation(previous):
        return True
    if not re.search(r"\b\d{1,2}\.$", previous):
        return False
    head = re.match(r"[\"'»„“”‘’(]*([A-Za-zÄÖÜäöüß]+)", following)
    if head is None:
        return False
    word = head.group(1).lower()
    if word == "mal":
        # "zum 3. Mal" is an ordinal; "Das kostet 3. Mal sehen" is not.
        return bool(re.search(r"\b(?:zum|beim|am|das)\s+\d{1,2}\.$", previous, re.IGNORECASE))
    return word in _ORDINAL_HEADS


def _pause_ms(sentence: str) -> int:
    tail = sentence.rstrip("\"'»“”‘’)] ")
    return _TERMINAL_PAUSE.get(tail[-1] if tail else ".", 320)


def _split_long(sentence: str, limit: int) -> Iterable[str]:
    while len(sentence) > limit:
        cut = max(
            sentence.rfind(", ", 0, limit),
            sentence.rfind("; ", 0, limit),
            sentence.rfind(": ", 0, limit),
            sentence.rfind(" ", 0, limit),
        )
        if cut < limit // 3:
            break
        yield sentence[:cut + 1].strip()
        sentence = sentence[cut + 1:].strip()
    if sentence:
        yield sentence


def split_sentences(text: str) -> list[tuple[str, int]]:
    """Split narration into sentences with a natural pause after each one."""
    paragraphs = [item.strip() for item in re.split(r"\n\s*\n", text) if item.strip()]
    parts: list[tuple[str, int]] = []
    for index, paragraph in enumerate(paragraphs):
        flat = re.sub(r"\s+", " ", paragraph).strip()
        merged: list[str] = []
        for piece in _SENTENCE_SPLIT.split(flat):
            piece = piece.strip()
            if not piece:
                continue
            if merged and _continues_sentence(merged[-1], piece):
                merged[-1] = f"{merged[-1]} {piece}"
            else:
                merged.append(piece)
        for sentence in merged:
            for chunk in _split_long(sentence, _MAX_SENTENCE_CHARS):
                parts.append((chunk, _pause_ms(chunk)))
        if index < len(paragraphs) - 1 and parts:
            sentence, pause = parts[-1]
            parts[-1] = (sentence, pause + 220)
    return parts


def _length_scale(rate: int) -> float:
    """Map the Studio's 80–320 rate onto Piper's length scale."""
    speed = DEFAULT_RATE / max(80, min(int(rate), 320))
    return max(0.65, min(speed, 1.75))


def _synthesis_config(length_scale: float, info: VoiceInfo) -> Any:
    from piper_tts import SynthesisConfig

    return SynthesisConfig(
        length_scale=length_scale,
        noise_scale=0.667,
        noise_w_scale=0.8,
        normalize_audio=False,
        volume=1.0,
        speaker_id=0 if info.speakers > 1 else None,
    )


def _wav_seconds(path: Path) -> float:
    with wave.open(str(path), "rb") as handle:
        return handle.getnframes() / max(1, handle.getframerate())


def _measured_loudnorm(ffmpeg: str, source: Path) -> str | None:
    """Measure the cleaned signal so the final linear pass lands on -16 LUFS."""
    result = subprocess.run(
        [ffmpeg, "-nostdin", "-hide_banner", "-nostats", "-i", str(source),
         "-af", f"{_PRE_CHAIN},loudnorm=I=-16:TP=-1.5:LRA=9:print_format=json",
         "-f", "null", "-"],
        capture_output=True, text=True, timeout=60, check=False,
    )
    log = result.stderr
    start, end = log.rfind("{"), log.rfind("}")
    if start < 0 or end <= start:
        return None
    try:
        data = json.loads(log[start:end + 1])
    except json.JSONDecodeError:
        return None
    if not isinstance(data, dict) or data.get("input_i") in {None, "-inf", "inf", "-nan"}:
        return None
    return (
        "loudnorm=I=-16:TP=-1.5:LRA=9"
        f":measured_I={data.get('input_i')}:measured_TP={data.get('input_tp')}"
        f":measured_LRA={data.get('input_lra')}:measured_thresh={data.get('input_thresh')}"
        f":offset={data.get('target_offset')}:linear=true"
    )


def _master_chain(ffmpeg: str, source: Path) -> str:
    level = _measured_loudnorm(ffmpeg, source) or "loudnorm=I=-16:TP=-1.5:LRA=9"
    tail = max(0.0, _wav_seconds(source) - 0.04)
    return (
        f"{_PRE_CHAIN},{level},"
        f"afade=t=in:st=0:d=0.008,afade=t=out:st={tail:.3f}:d=0.04,"
        f"aresample={OUTPUT_RATE}"
    )


def master(source: Path, target: Path) -> bool:
    """Clean and normalize a take. Returns False when FFmpeg is unavailable."""
    ffmpeg = shutil.which("ffmpeg")
    if not ffmpeg:
        return False
    try:
        chain = _master_chain(ffmpeg, source)
        result = subprocess.run(
            [ffmpeg, "-nostdin", "-hide_banner", "-loglevel", "error", "-y",
             "-i", str(source), "-af", chain, "-ar", str(OUTPUT_RATE), "-ac", "1",
             "-c:a", "pcm_s16le", str(target)],
            capture_output=True, text=True, timeout=120, check=False,
        )
    except (OSError, ValueError, subprocess.SubprocessError):
        LOGGER.warning("Narration mastering failed; keeping the raw take.")
        return False
    if result.returncode != 0:
        LOGGER.warning("Narration mastering failed: %s", (result.stderr or "").strip()[:300])
        return False
    return target.is_file() and target.stat().st_size > 1024


def master_in_place(path: str | Path) -> None:
    """Master a WAV in place; keep the original when FFmpeg is unavailable."""
    target = Path(path)
    with tempfile.NamedTemporaryFile(
        prefix="fs_master_", suffix=".wav", dir=target.parent, delete=False,
    ) as handle:
        mastered = Path(handle.name)
    try:
        if master(target, mastered):
            os.replace(mastered, target)
    finally:
        mastered.unlink(missing_ok=True)


def synthesize(text: str, output: str | Path, *, voice_id: str, rate: int = DEFAULT_RATE) -> None:
    """Render ``text``, translating engine faults into ``VoiceError``."""
    try:
        _synthesize(text, output, voice_id=voice_id, rate=rate)
    except VoiceError:
        raise
    except Exception as error:
        raise VoiceError(f"Neural narration failed ({type(error).__name__}).") from error


def _synthesize(text: str, output: str | Path, *, voice_id: str, rate: int) -> None:
    info = find(voice_id)
    parts = split_sentences(text)
    if not parts:
        raise VoiceError("The narrator script is empty.")
    engine = _load_voice(info)
    sample_rate = int(getattr(engine.config, "sample_rate", 0) or info.sample_rate)
    if sample_rate <= 0:
        raise VoiceError("The neural voice reports no sample rate.")

    def silence(milliseconds: int) -> np.ndarray:
        return np.zeros(int(sample_rate * milliseconds / 1000), dtype="<i2")

    frames: list[np.ndarray] = [silence(120)]
    with _voice_lock(info.path):
        for index, (sentence, pause) in enumerate(parts):
            tempo = _length_scale(rate) * _TEMPO_PATTERN[index % len(_TEMPO_PATTERN)]
            config = _synthesis_config(tempo, info)
            chunks = [
                np.frombuffer(chunk.audio_int16_bytes, dtype="<i2")
                for chunk in engine.synthesize(sentence, syn_config=config)
            ]
            audio = np.concatenate(chunks) if chunks else np.empty(0, dtype="<i2")
            if audio.size == 0:
                raise VoiceError("The neural voice produced no audio for this script.")
            frames.append(audio)
            frames.append(silence(pause))
    frames.append(silence(240))
    pcm = np.concatenate(frames)

    target = Path(output)
    target.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(
        prefix="fs_voice_", suffix=".wav", dir=target.parent, delete=False,
    ) as handle:
        raw = Path(handle.name)
    try:
        with wave.open(str(raw), "wb") as wav:
            wav.setnchannels(1)
            wav.setsampwidth(2)
            wav.setframerate(sample_rate)
            wav.writeframes(pcm.tobytes())
        if not master(raw, target):
            shutil.copyfile(raw, target)
    finally:
        raw.unlink(missing_ok=True)
