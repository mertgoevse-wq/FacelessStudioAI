"""Minimal Setup.exe bootstrap for the per-user Faceless Studio AI install.

PyInstaller embeds ``build/release/setup`` as ``payload/``. This process only
locates and executes the reviewed ``install.cmd`` from that payload; all file
copying, shortcut and registry work stays in install.cmd/install.ps1.
"""

from __future__ import annotations

import os
import subprocess
import sys
from pathlib import Path


def main() -> int:
    bundle_root = Path(getattr(sys, "_MEIPASS", Path(__file__).resolve().parent))
    install_cmd = bundle_root / "payload" / "install.cmd"
    if not install_cmd.is_file():
        print(f"Installer payload is incomplete: {install_cmd}", file=sys.stderr)
        return 1
    env = os.environ.copy()
    if "--silent" in sys.argv:
        env["FACELESS_SILENT"] = "1"
    completed = subprocess.run(
        ["cmd.exe", "/c", str(install_cmd)],
        env=env,
        cwd=str(install_cmd.parent),
        check=False,
    )
    return completed.returncode


if __name__ == "__main__":
    raise SystemExit(main())
