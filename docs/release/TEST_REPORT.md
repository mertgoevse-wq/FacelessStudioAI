# Test Report — Faceless Studio AI 2.7.0

Stand: 04.12.2026. Alle Angaben stammen aus tatsächlich ausgeführten
Kommandos; Artefaktgrößen und SHA256 stehen ausschließlich in
`dist/BUILD_MANIFEST.json` und `dist/SHA256SUMS.txt`.

## Automatisierte Tests

| Kommando | Ergebnis |
|---|---|
| `pytest tests --ignore=tests/test_capture_github.py` | **176 passed** |
| `ruff check scripts tests` | All checks passed |

Neu in dieser Runde: Runtime-/Champion-Tests, gepinnte Upstream-Adapter,
VIDEO.md-v1-Export/Validierung und der Portable-Smoke-Runner.

## Capture-Suite (opt-in)

`tests/test_capture_github.py` führt echte Playwright-Captures gegen GitHub
aus und ist mit `network` markiert. Zwei Läufe blieben ohne Abschluss und
werden **nicht** als bestanden gezählt. Bewusster Aufruf:
`pytest -o addopts="" -m network tests/test_capture_github.py`.

## Release-Test

- Finaler Build; Zeitpunkt, Größen und Hashes stehen im BUILD_MANIFEST.
- Portable-EXE mit frischem `FACELESS_DATA_DIR` und `FACELESS_HEADLESS=1`
  über `scripts/smoke_portable.py` gestartet.
- Health OK, 21 Effekte, 6 Templates, Champion v1/verified; Projekt + 2 Clips
  + Dissolve (12 F) + echter Render `done` (18.583 Bytes); Port danach zu.
- Clean-Archive-Build aus `git archive HEAD` regenerierte 21/21 und 6/6
  Vorschauen; SHA256 3× OK. Details: `docs/mission/CLEAN_BUILD_REPORT.md`.
- `sha256sum -c SHA256SUMS.txt`: 3× OK (LF-Zeilenenden).

## Nicht durchgeführt

- Interaktive Installation des Setup-SFX (keine synthetische Eingabe in
  native Dialoge).
- Visuelle Prüfung des nativen Edge-App-Fensters (nur HTTP/UI im Browser).
- Deinstallation über die Registry (Uninstaller-String per Test geprüft,
  nicht ausgeführt).
