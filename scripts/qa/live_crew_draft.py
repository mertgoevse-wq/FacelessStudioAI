#!/usr/bin/env python3
"""Run one real parallel ProductionDraft against a live Studio server.

The script uses only the public HTTP API and persists a machine-readable
report. It is intentionally a QA tool, not part of the application runtime:
it creates a project, runs the five-role crew, and checks that the provider
results were persisted without selecting a paid or unknown-price route.

Example::

    python scripts/qa/live_crew_draft.py --base http://127.0.0.1:8080 \
        --out docs/mission/live-parallel-draft-repro.json
"""

from __future__ import annotations

import argparse
import json
import time
from datetime import UTC, datetime
from pathlib import Path
from typing import Any
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

DEFAULT_BASE = "http://127.0.0.1:8080"
DEFAULT_OUT = Path(".tmp/live-parallel-draft.json")
BRIEF = (
    "A quiet, tactile launch film for a fictional reusable travel bottle called "
    "AURA ONE. Show condensation, brushed aluminium and a single hand movement. "
    "No invented claims, prices or statistics. Vertical 9:16, natural sound, "
    "one restrained title card."
)


def call(base: str, path: str, *, method: str = "GET", body: dict[str, Any] | None = None) -> dict[str, Any]:
    data = None if body is None else json.dumps(body).encode("utf-8")
    headers = {"Content-Type": "application/json"} if data else {}
    request = Request(base.rstrip("/") + path, data=data, headers=headers, method=method)
    try:
        with urlopen(request, timeout=30) as response:
            return json.load(response)
    except (HTTPError, URLError, TimeoutError) as exc:
        raise SystemExit(f"error: {method} {path} failed: {exc}") from exc


def overlap(results: list[dict[str, Any]], roles: tuple[str, str]) -> bool:
    members = [item for item in results if item.get("role") in roles]
    return (
        len(members) == 2
        and max(item["started_at"] for item in members)
        < min(item["finished_at"] for item in members)
    )


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--base", default=DEFAULT_BASE, help="running Studio base URL")
    parser.add_argument("--out", default=str(DEFAULT_OUT), help="JSON report path")
    parser.add_argument("--title", default="Provider Crew Verification", help="project title")
    parser.add_argument("--brief", default=BRIEF, help="production brief")
    parser.add_argument(
        "--expect-providers",
        default="",
        help="comma-separated provider ids that must be the exact result set",
    )
    parser.add_argument("--wait-seconds", type=int, default=420, help="maximum draft wait")
    args = parser.parse_args(argv)
    base = args.base.rstrip("/")

    project = call(
        base,
        "/api/studio/projects",
        method="POST",
        body={"title": args.title, "width": 1080, "height": 1920, "fps": 30},
    )["project"]
    project_id = project["id"]
    started = datetime.now(UTC).isoformat()
    response = call(
        base,
        f"/api/studio/projects/{project_id}/production-draft",
        method="POST",
        body={"brief": args.brief, "parallel": True},
    )
    draft_id = response["draft"]["id"]
    print(f"project={project_id} draft={draft_id}")
    deadline = time.monotonic() + max(30, args.wait_seconds)
    draft = response["draft"]
    while time.monotonic() < deadline:
        draft = call(base, f"/api/studio/projects/{project_id}/production-draft")["draft"]
        if draft["status"] in {"done", "failed", "cancelled"}:
            break
        time.sleep(2)
    else:
        draft = call(base, f"/api/studio/projects/{project_id}/production-draft")["draft"]

    results = draft.get("results") or []
    roles = sorted({item["role"] for item in results})
    providers = sorted({item["provider_id"] for item in results})
    expected_providers = sorted(item.strip() for item in args.expect_providers.split(",") if item.strip())
    reloaded = call(base, f"/api/studio/projects/{project_id}/production-draft")["draft"]
    checks = {
        "completed": draft.get("status") == "done",
        "persisted": reloaded.get("id") == draft_id,
        "five_roles": roles == ["cinematographer", "qa", "researcher", "sound", "writer"],
        "two_providers": len(providers) >= 2,
        "all_role_applied": all(item.get("role_applied") for item in results),
        "no_role_fallback": all(not item.get("role_fallback") for item in results),
        "all_cost_status_free": all(item.get("cost_status") == "free" for item in results),
        "no_reported_cost": all(item.get("reported_cost_usd") in (None, 0) for item in results),
        "writer_researcher_overlap": overlap(results, ("writer", "researcher")),
        "cinematographer_sound_overlap": overlap(results, ("cinematographer", "sound")),
    }
    if expected_providers:
        checks["expected_free_providers"] = providers == expected_providers
    report = {
        "checked_at": datetime.now(UTC).isoformat(),
        "base_url": base,
        "project": {"id": project_id, "title": project["title"]},
        "started_at": started,
        "brief": args.brief,
        "draft": draft,
        "roles": roles,
        "providers": providers,
        "expected_providers": expected_providers,
        "checks": checks,
        "passed": all(checks.values()),
    }
    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(checks, ensure_ascii=False, indent=2))
    print(f"wrote {out}")
    return 0 if report["passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
