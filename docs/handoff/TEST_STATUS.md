# Test Status — Faceless Studio AI

Stand: 04.12.2026. Maßgeblich ist `docs/mission/TEST_EVIDENCE.md`.

## Verifiziert

- **Python-Suite mit Upstream-Inhalten auf den Pins:** 177 passed, 0 failed
  (`tests/test_capture_github.py` ausgeschlossen).
- **Frisches `git archive` ohne Submodule:** 172 passed, 5 skipped, 0 failed.
  Die Skips sind die Upstream-Tests, nicht als bestanden gezählt.
- **Ruff:** `ruff check scripts tests` → All checks passed.
- **Clean-Build:** neue CPython-3.14.7-venv, `requirements-build.txt`; 21/21
  Effekt- und 6/6 Template-Vorschauen, SHA256 3× OK.
- **Portable-Smoke:** Health, 21 Effekte, 6 Templates, Champion v1/verified,
  Projekt + 2 Clips + Dissolve (12 F), Render `done` (18.583 Bytes), Port zu.

## Nicht verifiziert / nicht gezählt

- **Playwright-Capture-Suite:** opt-in, zwei Läufe ohne Abschluss; nicht als
  bestanden gezählt.
- **Interaktive Setup-/Uninstaller-Prüfung:** nicht ausgeführt.
- **Visuelle Prüfung des nativen Edge-Fensters:** in diesem Lauf nicht
  durchgeführt.
- **Capsule-Generierung:** Upstream-Validator scheitert auf Windows an einem
  reproduzierbaren Pfadfehler; PARTIAL, kein PASS.
