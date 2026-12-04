# Test Report — Faceless Studio AI 2.7.0

Stand: 04.12.2026. Alle Angaben stammen aus tatsächlich ausgeführten
Kommandos; Artefaktgrößen und SHA256 stehen ausschließlich in
`dist/BUILD_MANIFEST.json` und `dist/SHA256SUMS.txt`.

## Automatisierte Tests

| Kommando | Ergebnis |
|---|---|
| `pytest tests` (Capture-Suite per `pytest.ini` deselected) | **165 passed**, 7 deselected |
| `ruff check scripts tests` | All checks passed |

Neu in dieser Runde: Regressionstests für Produktions-URLs, REA-Index-Merge,
Uninstaller-Pfad und Übergangs-Marker.

## Capture-Suite (opt-in)

`tests/test_capture_github.py` führt echte Playwright-Captures gegen GitHub
aus und ist mit `network` markiert. Zwei Läufe blieben ohne Abschluss und
werden **nicht** als bestanden gezählt. Bewusster Aufruf:
`pytest -o addopts="" -m network tests/test_capture_github.py`.

## Release-Test

- Finaler Build; Zeitpunkt, Größen und Hashes stehen im BUILD_MANIFEST.
- Portable-EXE aus `%TEMP%s_release_test3` mit frischem
  `FACELESS_DATA_DIR` gestartet.
- Health OK, beide Produktionen mit gültiger URL, Projekt + 2 Clips +
  Dissolve (12 F) + Render `done` (8,0 s), Frame zeigt „DISSOLVE 12F“.
- Nach Schließen: Port geschlossen, keine Restprozesse des Tests.
- `sha256sum -c SHA256SUMS.txt`: 3× OK (LF-Zeilenenden).

## Nicht durchgeführt

- Interaktive Installation des Setup-SFX (keine synthetische Eingabe in
  native Dialoge).
- Visuelle Prüfung des nativen Edge-App-Fensters (nur HTTP/UI im Browser).
- Deinstallation über die Registry (Uninstaller-String per Test geprüft,
  nicht ausgeführt).
