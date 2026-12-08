"""Render one short code film locally and write its measured evidence.

Run from the repository root:

    .\\.venv\\Scripts\\python.exe scripts/qa/code_film_check.py --root .tmp/code-film-live

No provider, cloud account or model download is used.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import shutil
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts"))

from studio import code_film, film_qc, film_style
from studio.service import StudioService

SHOT_PLAN = (
    "Shot 01: A paper lighthouse stands on a torn-cardboard cliff above a teal sea. "
    "Warm low sun rakes across the set while the lamp turns once. 2 seconds."
)


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--root", default=".tmp/code-film-live")
    parser.add_argument("--look", default="paper-diorama")
    parser.add_argument("--quality", default="preview")
    parser.add_argument("--evidence", default=".tmp/code-film-evidence.json")
    args = parser.parse_args()

    root = (ROOT / args.root).resolve()
    if root.exists():
        shutil.rmtree(root)
    root.mkdir(parents=True)
    studio = StudioService(root / "studio.db", media_dir=root / "media", render_dir=root / "renders")
    project = studio.create_project("Paper Light", width=640, height=360, fps=12)
    project_id = project["id"]
    status = code_film.status()
    if not status["available"]:
        print(json.dumps({"ok": False, "reason": status["reason"], "checks": status["checks"]}, indent=2))
        return 1

    started = time.monotonic()
    revision = studio.timeline(project_id)["revision"]
    placed = code_film.render_storyboard(
        studio, project_id, SHOT_PLAN, revision,
        width=project["width"], height=project["height"], fps=project["fps"],
        look=args.look, quality_key=args.quality, seed=2026,
        palette=list(film_style.look(args.look)["palette"]),
        on_event=lambda kind, message: print(f"[{kind}] {message}", flush=True),
    )
    render = studio.start_render(project_id, expected_revision=placed["revision"])
    deadline = time.monotonic() + 600
    while time.monotonic() < deadline:
        render = studio.get_render(render["id"])
        if render["status"] in {"done", "failed"}:
            break
        time.sleep(0.25)
    elapsed = round(time.monotonic() - started, 3)
    if render["status"] != "done":
        print(json.dumps({"ok": False, "reason": "render did not finish", "render": render}, indent=2))
        return 1

    film = Path(render["path"])
    report = film_qc.audit(film, plan=SHOT_PLAN, require_audio=False)
    film_qc.write_report(film, report)
    digest = hashlib.sha256(film.read_bytes()).hexdigest()
    evidence = {
        "ok": report["ok"],
        "engine": "code",
        "look": args.look,
        "quality": args.quality,
        "project": project_id,
        "revision": placed["revision"],
        "render_id": render["id"],
        "render": str(film.relative_to(ROOT)),
        "render_url": render["url"],
        "bytes": film.stat().st_size,
        "sha256": digest,
        "elapsed_s": elapsed,
        "renderer": status,
        "prompt": film_style.compile_prompt(
            shot=SHOT_PLAN, index=1, total=1, width=project["width"], height=project["height"],
            look_key=args.look, model=code_film.prompt_model(args.look),
        ).as_dict(),
        "tc": report,
    }
    target = (ROOT / args.evidence).resolve()
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(json.dumps(evidence, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(json.dumps(evidence, indent=2, ensure_ascii=True))
    return 0 if report["ok"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
