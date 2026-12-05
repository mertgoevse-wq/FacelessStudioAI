# Faceless Studio AI

- Start the desktop runtime with `.\Start-Studio.ps1` or
  `.\.venv\Scripts\python.exe desktop_launcher.py`. The latter also works
  when PowerShell script execution is disabled. The web workspaces are served
  by the same runtime under `web/studio`.
- Use `.\.venv\Scripts\python.exe -m pytest tests -q` for the
  project suite. In a sandbox, use a unique `--basetemp` path below
  `.tmp`, and point `TMP` and `TEMP` to `.tmp`. For visual and media
  QA use a separate `FACELESS_DATA_DIR` below `.tmp` and the harness in
  `scripts/qa/README.md`.
- Use the existing FastAPI, SQLite, FFmpeg and provider paths. Check the
  changed API and its normal UI entry point before checkpointing.
- Keep provider calls inside the existing zero-cost policy. Keep credentials
  in the Windows DPAPI vault. Do not copy credentials from other tools or
  include them in logs, test evidence or commits. The Codex probe uses an
  isolated profile.
- Make local Conventional Commits for verified work. Do not push. Check the
  staged diff, keep release artifacts intact, and measure available storage
  before large builds.
- Check the 300- and 10,080-minute Codex quotas via official status when
  available. Match windows by duration and use the smallest applicable
  reserve. At 8% or lower stop feature work, secure the checkpoint and hand
  off. Record unavailable quota as `UNKNOWN`.
- Keep current status in `docs/mission/CURRENT_STATE.json` and the next
  concrete action in `docs/mission/NEXT_CHECKPOINT.md`. Record what was
  exercised and where its evidence lives. Keep browser, native desktop,
  fixture, and live provider results distinct.
