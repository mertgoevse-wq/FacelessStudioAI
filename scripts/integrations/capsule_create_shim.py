"""Run the pinned Capsule Cinema package creator on Windows.

The creator validates its own output through the same consistency lint that
compares backslash paths to YAML slash paths. This shim applies the reviewed
in-memory normalization and then executes the upstream CLI unchanged.
"""

from __future__ import annotations

import argparse
import runpy
import sys
from pathlib import Path

from capsule_validate_shim import _windows_safe_lint_read_order


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Capsule package creator Windows shim")
    parser.add_argument("--root", required=True)
    parser.add_argument("creator_args", nargs=argparse.REMAINDER)
    args = parser.parse_args(argv)
    root = Path(args.root).expanduser().resolve()
    creator = root / "scripts" / "capsule_package_create.py"
    if not creator.is_file():
        print(f"creator missing: {creator}", file=sys.stderr)
        return 2
    creator_args = list(args.creator_args)
    if creator_args[:1] == ["--"]:
        creator_args = creator_args[1:]
    sys.path.insert(0, str(root / "lib"))
    sys.path.insert(0, str(root / "scripts"))
    import capsule_consistency_lint

    capsule_consistency_lint.CapsuleLint._lint_read_order = _windows_safe_lint_read_order
    sys.argv = [str(creator), *creator_args]
    runpy.run_path(str(creator), run_name="__main__")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
