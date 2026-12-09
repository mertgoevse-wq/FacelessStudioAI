"""Optional local Chatterbox narration engine.

Chatterbox is MIT-licensed, but its model weights are a separate download.
This adapter never downloads weights. It runs the model in an isolated Python
3.12 environment named by ``FACELESS_CHATTERBOX_PYTHON`` and uses the local
model directory named by ``FACELESS_CHATTERBOX_DIR``. Piper stays the
deterministic fallback when Chatterbox is absent.

English and Multilingual files are both recognised. The multilingual model
adds German; the English model is never used for a German script.
"""

from __future__ import annotations

import importlib.util
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path
from typing import Any

PREFIX = "chatterbox:"
VOICE_ID = f"{PREFIX}local"
ENGLISH_FILES = ("s3gen.safetensors", "tokenizer.json")
MULTILINGUAL_T3 = "t3_mtl23ls_v2.safetensors"
MULTILINGUAL_FILES = (
    MULTILINGUAL_T3,
    "s3gen.pt",
    "ve.pt",
    "grapheme_mtl_merged_expanded_v1.json",
)
WORKER = Path(__file__).with_name("chatterbox_worker.py")


class ChatterboxError(RuntimeError):
    """Chatterbox is missing or produced no usable audio."""


def model_dir() -> Path:
    override = os.environ.get("FACELESS_CHATTERBOX_DIR", "").strip()
    if override:
        return Path(override).expanduser()
    from app_paths import resource_root

    return resource_root() / "models" / "chatterbox"


def python_path() -> Path:
    override = os.environ.get("FACELESS_CHATTERBOX_PYTHON", "").strip()
    if override:
        return Path(override).expanduser()
    from app_paths import resource_root

    local = resource_root() / "models" / "chatterbox-env" / "Scripts" / "python.exe"
    return local if local.is_file() else Path(sys.executable)


def model_kind() -> str:
    root = model_dir()
    if root.is_dir() and all((root / name).is_file() for name in MULTILINGUAL_FILES):
        return "multilingual"
    if root.is_dir() and all((root / name).is_file() for name in ENGLISH_FILES) and (
        (root / "t3_cfg.safetensors").is_file() or (root / "t3_cfg.pt").is_file()
    ):
        return "english"
    return ""


def _package_available() -> bool:
    python = python_path()
    if python.resolve() == Path(sys.executable).resolve():
        return importlib.util.find_spec("chatterbox") is not None
    site = python.parent.parent / "Lib" / "site-packages" / "chatterbox"
    return site.is_dir()


def engine_available() -> bool:
    return bool(model_kind()) and _package_available()


def status() -> dict[str, Any]:
    kind = model_kind()
    package = _package_available()
    if engine_available():
        reason = ""
    elif not package:
        reason = (
            "Chatterbox runtime is not installed; run "
            "scripts/setup/install-chatterbox.ps1 or set FACELESS_CHATTERBOX_PYTHON."
        )
    elif not kind:
        reason = f"Chatterbox weights are not in {model_dir()}."
    else:
        reason = "Chatterbox could not be loaded."
    return {
        "id": "chatterbox",
        "label": "Chatterbox local",
        "available": engine_available(),
        "reason": reason,
        "model_dir": str(model_dir()),
        "model": kind or None,
        "python": str(python_path()),
        "languages": ["de", "en"] if kind == "multilingual" else (["en"] if kind else []),
        "license": "MIT (code and weights)",
        "offline": True,
        "voice_id": VOICE_ID,
    }


def voice() -> dict[str, str]:
    languages = status()["languages"]
    return {
        "id": VOICE_ID,
        "name": "Chatterbox · local neural (expressive)",
        "engine": "chatterbox",
        "language": "de" if "de" in languages else "en",
    }


def synthesize(text: str, output: str | Path, *, rate: int = 155, language: str = "en") -> None:
    del rate  # kept for the shared narrator signature
    kind = model_kind()
    if not engine_available():
        raise ChatterboxError(status()["reason"] or "Chatterbox is unavailable.")
    target = Path(output)
    target.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix="fs_chatterbox_") as temporary:
        script = Path(temporary) / "script.txt"
        script.write_text(text, encoding="utf-8")
        raw = Path(temporary) / "voice.wav"
        command = [
            str(python_path()), str(WORKER),
            "--model-dir", str(model_dir()),
            "--text-file", str(script),
            "--output", str(raw),
            "--language", language if kind == "multilingual" else "en",
        ]
        try:
            result = subprocess.run(
                command, check=False, capture_output=True, text=True, timeout=900,
                creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
            )
        except (OSError, subprocess.SubprocessError) as error:
            raise ChatterboxError(f"Chatterbox could not start ({type(error).__name__}).") from error
        if result.returncode != 0 or not raw.is_file():
            detail = (result.stderr or result.stdout or "").strip().splitlines()
            raise ChatterboxError(
                "Chatterbox synthesis failed."
                + (f" {detail[-1][:180]}" if detail else "")
            )
        ffmpeg = shutil.which("ffmpeg")
        if not ffmpeg:
            raise ChatterboxError("FFmpeg is needed to convert the Chatterbox WAV.")
        converted = subprocess.run(
            [ffmpeg, "-nostdin", "-hide_banner", "-loglevel", "error", "-y",
             "-i", str(raw), "-ar", "48000", "-ac", "1", "-c:a", "pcm_s16le", str(target)],
            capture_output=True, text=True, timeout=120, check=False,
        )
        if converted.returncode != 0 or not target.is_file():
            raise ChatterboxError("Chatterbox audio could not be converted to WAV.")
