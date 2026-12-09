"""Run Chatterbox inside its own Python 3.12 environment.

The main Studio venv stays on its pinned packages. This worker is started by
``chatterbox_voice.synthesize`` with the interpreter named by
``FACELESS_CHATTERBOX_PYTHON``. It reads the script from a UTF-8 file and
writes one WAV file.
"""

from __future__ import annotations

import argparse
from pathlib import Path


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--model-dir", required=True)
    parser.add_argument("--text-file", required=True)
    parser.add_argument("--output", required=True)
    parser.add_argument("--language", default="en")
    args = parser.parse_args()

    import torchaudio
    from chatterbox.mtl_tts import ChatterboxMultilingualTTS
    from chatterbox.tts import ChatterboxTTS

    model_dir = Path(args.model_dir)
    text = Path(args.text_file).read_text(encoding="utf-8")
    output = Path(args.output)
    if (model_dir / "t3_mtl23ls_v2.safetensors").is_file():
        model = ChatterboxMultilingualTTS.from_local(str(model_dir), device="cpu")
        audio = model.generate(text, language_id=args.language, exaggeration=0.55, cfg_weight=0.5)
    else:
        model = ChatterboxTTS.from_local(str(model_dir), device="cpu")
        audio = model.generate(text, exaggeration=0.55, cfg_weight=0.5)
    output.parent.mkdir(parents=True, exist_ok=True)
    torchaudio.save(str(output), audio.cpu(), model.sr)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
