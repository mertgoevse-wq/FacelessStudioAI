"""Windows-safe launcher for the pinned Capsule Cinema validator.

Upstream's consistency lint builds recipe paths with ``os.path.relpath`` and
compares them to YAML paths that always use forward slashes. On Windows the
left side contains backslashes, so every recipe is reported missing from
``read_order``. This shim patches only that comparison method in memory; the
upstream checkout is never modified. The validator itself still runs from the
pinned checkout and produces the authoritative JSON verdict.
"""

from __future__ import annotations

import argparse
import glob
import os
import runpy
import sys
from pathlib import Path


def _forward(path: str) -> str:
    return str(path).replace("\\", "/")


def _windows_safe_lint_read_order(self, capsule: dict) -> None:
    read_order = capsule.get("read_order") or {}
    staged: list[str] = []
    for stage, files in read_order.items():
        if not isinstance(files, list):
            self.errors.append(f"read_order.{stage} is not a list")
            continue
        staged.extend(_forward(item) for item in files)
    for rel in staged:
        if not self._rel_exists(rel):
            self.errors.append(f"read_order file missing: {rel}")
    recipes = sorted(
        _forward(os.path.relpath(path, self.capsule_dir))
        for path in glob.glob(os.path.join(self.capsule_dir, "recipes", "*.md"))
    )
    for rel in recipes:
        if rel not in staged:
            self.errors.append(f"recipe not listed in read_order: {rel}")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Capsule validator Windows path shim")
    parser.add_argument("--root", required=True)
    parser.add_argument("--json", action="store_true")
    parser.add_argument("--warnings-ok", action="store_true")
    parser.add_argument("capsule_dir")
    args = parser.parse_args(argv)

    root = Path(args.root).expanduser().resolve()
    validator = root / "scripts" / "capsule_package_validate.py"
    if not validator.is_file():
        print(f"validator missing: {validator}", file=sys.stderr)
        return 2
    sys.path.insert(0, str(root / "lib"))
    sys.path.insert(0, str(root / "scripts"))
    import capsule_consistency_lint

    capsule_consistency_lint.CapsuleLint._lint_read_order = _windows_safe_lint_read_order

    validator_args = [str(validator)]
    if args.json:
        validator_args.append("--json")
    if args.warnings_ok:
        validator_args.append("--warnings-ok")
    validator_args.append(str(Path(args.capsule_dir).expanduser().resolve()))
    sys.argv = validator_args
    runpy.run_path(str(validator), run_name="__main__")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
