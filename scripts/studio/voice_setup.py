r"""Download and install local Piper narration voices.

Run from the repository root:

    .\.venv\Scripts\python.exe -m pip install -r requirements-voice.txt
    $env:PYTHONPATH = "scripts"
    .\.venv\Scripts\python.exe -m studio.voice_setup --list
    .\.venv\Scripts\python.exe -m studio.voice_setup de_DE-thorsten-medium

Every archive comes from the public sherpa-onnx release and is extracted to
``models/voice``. Nothing is fetched at narration time.
"""

from __future__ import annotations

import argparse
import shutil
import sys
import tarfile
import tempfile
from pathlib import Path

import requests
from studio.voice import CATALOG, model_url, voice_root

TIMEOUT = (10, 120)


def install(key: str, root: Path) -> Path:
    """Download one catalog voice and move its model folder into ``root``."""
    if key not in CATALOG:
        raise SystemExit(f"Unknown voice '{key}'. Use --list to see the catalog.")
    folder = root / f"vits-piper-{key}"
    if (folder / f"{key}.onnx").is_file():
        return folder
    root.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix="fs_voice_", dir=root) as work:
        archive = Path(work) / f"{key}.tar.bz2"
        with requests.get(model_url(key), stream=True, timeout=TIMEOUT) as response:
            response.raise_for_status()
            total = int(response.headers.get("content-length") or 0)
            done = 0
            with archive.open("wb") as handle:
                for block in response.iter_content(1 << 20):
                    handle.write(block)
                    done += len(block)
                    if total:
                        print(f"\r  {done / total:6.1%}  {done >> 20} MiB", end="", flush=True)
        if total:
            print()
        with tarfile.open(archive, "r:bz2") as tar:
            tar.extractall(work, filter="data")
        extracted = Path(work) / f"vits-piper-{key}"
        model = extracted / f"{key}.onnx"
        if not model.is_file() or not Path(f"{model}.json").is_file():
            raise SystemExit(f"The archive for {key} is incomplete.")
        if folder.exists():
            shutil.rmtree(folder)
        shutil.move(str(extracted), str(folder))
    return folder


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Install local neural narration voices.")
    parser.add_argument("voices", nargs="*", help="Voice keys to install.")
    parser.add_argument("--list", action="store_true", help="Show the catalog and installed voices.")
    parser.add_argument("--dir", help="Install into this folder instead of models/voice.")
    args = parser.parse_args(argv)
    root = Path(args.dir).expanduser() if args.dir else voice_root()
    if args.list or not args.voices:
        installed = {path.name.removeprefix("vits-piper-") for path in root.glob("vits-piper-*")}
        for key, item in CATALOG.items():
            mark = "installed" if key in installed else "available"
            print(f"{key:38} {mark:10} {item['language']}  {item['note']}")
        print(f"\nFolder: {root}")
        return 0
    for key in args.voices:
        print(f"Installing {key} …")
        folder = install(key, root)
        print(f"  {folder}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
