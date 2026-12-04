# Test Report — Faceless Studio AI 2.7.0

Stand: 04.12.2026. Alle Angaben stammen aus tatsächlich ausgeführten
Kommandos; Artefaktgrößen und SHA256 stehen ausschließlich in
`dist/BUILD_MANIFEST.json` und `dist/SHA256SUMS.txt`.

## Automatisierte Tests

| Kommando | Ergebnis |
|---|---|
| `pytest tests --ignore=tests/test_capture_github.py` (mit Upstream-Inhalten auf den Pins) | **177 passed** |
| `pytest tests --ignore=tests/test_capture_github.py` (Archiv ohne Submodule) | **172 passed, 5 skipped** |
| `ruff check scripts tests` | All checks passed |

Die fünf Skips im Archiv sind die Upstream-Tests, deren Submodule dort
bewusst fehlen; sie werden nicht als bestanden gezählt. Neu in dieser Runde:
Runtime-/Champion-Tests, gepinnte Upstream-Adapter, VIDEO.md-v1-Export/
Validierung und der Portable-Smoke-Runner.

## Frischer Checkout / Toolchain

- Neue CPython-3.14.7-Build-venv; nur `requirements-build.txt`, `pip check`
  ohne Befund (kein pytest/ruff in der Build-venv).
- Archiv aus dem Release-Commit ohne `.git` und ohne Upstream-Inhalte.
- Build erfolgreich; 21/21 Effekt- und 6/6 Template-Vorschauen regeneriert.
- Finale Größen/Hashes stehen in `dist/BUILD_MANIFEST.json` und
  `dist/SHA256SUMS.txt`; `sha256sum -c` ist 3× OK.
- SBOM: 34 Laufzeitpakete, keine Dev-Pakete; Lizenztexte in `licenses/`,
  ZIP und Setup.
- Details: `docs/mission/CLEAN_BUILD_REPORT.md`.

## Release-Test

- Portable-EXE mit frischem `FACELESS_DATA_DIR` und `FACELESS_HEADLESS=1`
  über `scripts/smoke_portable.py` gestartet.
- Health OK, 21 Effekte, 6 Templates, Champion v1/verified; Projekt + 2 Clips
  + Dissolve (12 F) + echter Render `done` (18.583 Bytes); Port danach zu.
- Die Portable-App meldet erwartungsgemäß `rea_available=false` und
  `capsule_available=false`, weil die gepinnten Upstream-Quellen nicht in die
  EXE gebündelt werden. `videomd==1.2.0` bleibt für native Exporte verfügbar.

## Capture-Suite (opt-in)

`tests/test_capture_github.py` führt echte Playwright-Captures gegen GitHub
aus und ist mit `network` markiert. Zwei Läufe blieben ohne Abschluss und
werden **nicht** als bestanden gezählt. Bewusster Aufruf:
`pytest -o addopts="" -m network tests/test_capture_github.py`.

## Nicht durchgeführt

- Interaktive Installation des Setup-SFX (keine synthetische Eingabe in
  native Dialoge).
- Visuelle Prüfung des nativen Edge-App-Fensters (nur HTTP/UI im Browser).
- Deinstallation über die Registry (Uninstaller-String per Test geprüft,
  nicht ausgeführt).
- Capsule-Generierung; der Upstream-Validator scheitert auf Windows an einem
  reproduzierbaren Pfadfehler. Das ist ein PARTIAL, kein PASS.
