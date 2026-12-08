"""Check the Studio ComfyUI path against a running local ComfyUI.

The harness talks to a Studio server on a loopback origin, asks ComfyUI for one
image through the Studio job route, waits for the import and verifies the
stored image. It uses a disposable Studio project; run it against an isolated
``FACELESS_DATA_DIR`` so the QA asset and project stay out of real data.

Example:

    python scripts/qa/comfy_check.py --base http://127.0.0.1:8140 \
        --out .tmp/comfy-check.json
"""

from __future__ import annotations

import argparse
import io
import json
import time
import uuid
from pathlib import Path

import httpx
from PIL import Image

TERMINAL = {"done", "failed"}


def request(client: httpx.Client, method: str, path: str, *, body: dict | None = None) -> dict:
    response = client.request(method, path, json=body)
    if response.status_code >= 400:
        detail = ""
        try:
            detail = response.json().get("detail") or response.json().get("error") or ""
        except ValueError:
            pass
        raise SystemExit(f"{method} {path} -> HTTP {response.status_code}: {detail}")
    return response.json()


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--base", default="http://127.0.0.1:8080", help="Studio origin, no path.")
    parser.add_argument("--checkpoint", help="Checkpoint name. Defaults to the first installed model.")
    parser.add_argument("--prompt", default="A quiet paper lantern on a windowsill, soft evening light")
    parser.add_argument("--steps", type=int, default=12)
    parser.add_argument("--timeout", type=float, default=900)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    base = args.base.rstrip("/")
    if not base.startswith("http://127.0.0.1:") and not base.startswith("http://localhost:"):
        raise SystemExit("Use a loopback Studio origin such as http://127.0.0.1:8140.")

    started = time.time()
    with httpx.Client(base_url=base, timeout=30, trust_env=False) as client:
        status = request(client, "GET", "/api/studio/comfy/status")["comfy"]
        if not status["reachable"]:
            raise SystemExit(f"ComfyUI is not reachable: {status['hint']}")
        checkpoint = args.checkpoint or (status["checkpoints"] or [None])[0]
        if not checkpoint:
            raise SystemExit("ComfyUI reports no checkpoint.")
        if checkpoint not in status["checkpoints"]:
            raise SystemExit(f"Checkpoint {checkpoint!r} is not installed in ComfyUI.")

        project = request(client, "POST", "/api/studio/projects", body={
            "title": f"ComfyUI QA {uuid.uuid4().hex[:6]}", "width": 1080, "height": 1920, "fps": 30,
        })["project"]
        job = request(client, "POST", "/api/studio/comfy/jobs", body={
            "prompt": args.prompt, "checkpoint": checkpoint,
            "width": project["width"], "height": project["height"], "steps": args.steps,
        })["job"]
        deadline = time.monotonic() + args.timeout
        while job["phase"] not in TERMINAL:
            if time.monotonic() > deadline:
                raise SystemExit(f"ComfyUI job {job['id']} did not finish within {args.timeout:g} s.")
            time.sleep(1)
            job = request(client, "GET", f"/api/studio/comfy/jobs/{job['id']}")["job"]
        if job["phase"] != "done":
            raise SystemExit(f"ComfyUI job failed: {job['error']}")
        asset = job["asset"]
        if asset.get("kind") != "image" or not asset.get("url"):
            raise SystemExit(f"Studio imported an unexpected asset: {asset}")

        image_response = client.get(asset["url"])
        image_response.raise_for_status()
        image = Image.open(io.BytesIO(image_response.content))
        width, height = image.size
        image.verify()
        if [width, height] != [job["width"], job["height"]]:
            raise SystemExit(
                f"Studio reported {job['width']}x{job['height']} but stored {width}x{height}."
            )
        elapsed = round(time.time() - started, 2)
        evidence = {
            "base": base,
            "studio_project": project["id"],
            "comfyui": {
                "version": status["version"], "device": status["device"],
                "checkpoint": checkpoint, "queue": status["queue"],
            },
            "job": {
                "id": job["id"], "prompt_id": job["prompt_id"], "phase": job["phase"],
                "project_canvas": [project["width"], project["height"]],
                "generated": [job["width"], job["height"]], "steps": job["steps"],
                "elapsed_s": job["elapsed_s"], "imported_asset": asset["name"],
                "stored_pixels": [width, height], "bytes": len(image_response.content),
            },
            "wall_clock_s": elapsed,
            "note": "Real local ComfyUI inference through the Studio job route; no external provider.",
        }
        args.out.parent.mkdir(parents=True, exist_ok=True)
        args.out.write_text(json.dumps(evidence, indent=2) + "\n", encoding="utf-8")
        print(json.dumps(evidence, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
