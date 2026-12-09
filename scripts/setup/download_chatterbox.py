"""Download the Chatterbox Multilingual files into a local folder.

Run this with the isolated Chatterbox Python. The Studio adapter never calls
Hugging Face on its own.
"""

from __future__ import annotations

import argparse
from pathlib import Path

from huggingface_hub import hf_hub_download

FILES = (
    "ve.pt",
    "s3gen.pt",
    "t3_mtl23ls_v2.safetensors",
    "grapheme_mtl_merged_expanded_v1.json",
    "conds.pt",
    "Cangjie5_TC.json",
)


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--dest", required=True)
    args = parser.parse_args()
    destination = Path(args.dest).resolve()
    destination.mkdir(parents=True, exist_ok=True)
    for name in FILES:
        print(f"download: {name}", flush=True)
        hf_hub_download(
            repo_id="ResembleAI/chatterbox",
            filename=name,
            local_dir=str(destination),
        )
    print(destination)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
