"""Optional local Chatterbox narration engine.

Chatterbox is MIT-licensed, but its model weights are a separate download.
This adapter never downloads weights: it only uses a local model directory
specified by ``FACELESS_CHATTERBOX_DIR`` (default ``models/chatterbox``) and
reports a concrete reason when the package or weights are absent. Piper stays
the deterministic fallback on machines where Chatterbox does not fit.
"""

from __future__ import annotations

import os
import shutil
import subprocess
import tempfile
from pathlib import Path
from typing import Any

PREFIX = "chatterbox:"
VOICE_ID = f"{PREFIX}local"
REQUIRED = ("t3_cfg.safetensors", "s3gen.safetensors", "ve.safetensors", "tokenizer.json")


class ChatterboxError(RuntimeError):
    """Chatterbox is missing or produced no usable audio."""


def model_dir() -> Path:
    override = os.environ.get("FACELESS_CHATTERBOX_DIR", "").strip()
    if override:
        return Path(override).expanduser()
    from app_paths import resource_root

    return resource_root() / "models" / "chatterbox"


def _files_present() -> bool:
    root = model_dir()
    return root.is_dir() and all((root / name).is_file() for name in REQUIRED)


def engine_available() -> bool:
    if not _files_present():
        return False
    try:
        import chatterbox  # noqa: F401 - presence is the capability check
    except Exception:  # noqa: BLE001 - a broken optional install must not break Piper
        return False
    return True


def status() -> dict[str, Any]:
    present = _files_present()
    try:
        import chatterbox  # noqa: F401
        package = True
    except Exception:  # noqa: BLE001
        package = False
    if engine_available():
        reason = ""
    elif not package:
        reason = "Chatterbox package is not installed; install requirements-chatterbox.txt."
    elif not present:
        reason = f"Chatterbox weights are not in {model_dir()}."
    else:
        reason = "Chatterbox could not be loaded."
    return {
        "id": "chatterbox",
        "label": "Chatterbox local",
        "available": engine_available(),
        "reason": reason,
        "model_dir": str(model_dir()),
        "license": "MIT (code and weights)",
        "offline": True,
        "voice_id": VOICE_ID,
    }


def voice() -> dict[str, str]:
    return {
        "id": VOICE_ID,
        "name": "Chatterbox · local neural (expressive)",
        "engine": "chatterbox",
        "language": "en",
    }


def synthesize(text: str, output: str | Path, *, rate: int = 155) -> None:
    del rate  # kept for the shared narrator signature
    if not engine_available():
        raise ChatterboxError(status()["reason"] or "Chatterbox is unavailable.")
    try:
        import torchaudio
        from chatterbox.tts import ChatterboxTTS
    except Exception as error:
        raise ChatterboxError(
            "Chatterbox needs its optional Python packages; install requirements-chatterbox.txt."
        ) from error
    try:
        model = ChatterboxTTS.from_local(str(model_dir()), device="cpu")
        audio = model.generate(
            text,
            exaggeration=0.55,
            cfg_weight=0.5,
        )
        target = Path(output)
        target.parent.mkdir(parents=True, exist_ok=True)
        with tempfile.NamedTemporaryFile(
            prefix="fs_chatterbox_", suffix=".wav", dir=target.parent, delete=False,
        ) as handle:
            raw = Path(handle.name)
        try:
            torchaudio.save(str(raw), audio.cpu(), model.sr)
            ffmpeg = shutil.which("ffmpeg")
            if not ffmpeg:
                shutil.copyfile(raw, target)
            else:
                result = subprocess.run(
                    [ffmpeg, "-nostdin", "-hide_banner", "-loglevel", "error", "-y",
                     "-i", str(raw), "-ar", "48000", "-ac", "1", "-c:a", "pcm_s16le", str(target)],
                    capture_output=True, text=True, timeout=120, check=False,
                )
                if result.returncode != 0 or not target.is_file():
                    raise ChatterboxError("Chatterbox audio could not be converted to WAV.")
        finally:
            raw.unlink(missing_ok=True)
    except ChatterboxError:
        raise
    except Exception as error:
        raise ChatterboxError(f"Chatterbox synthesis failed ({type(error).__name__}).") from error
