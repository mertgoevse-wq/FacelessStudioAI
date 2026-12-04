# Test Evidence

Alle Kommandos mit `PYTHONPATH=".;scripts"` und `PYTHONIOENCODING=utf-8`.

## Automatisierte Suite

| Lauf | Ergebnis | Zeit |
|---|---|---|
| Volle Suite ohne Capture, nach Launcher-/Upstream-Block | **176 passed** | 40,22 s |
| Neue Upstream-/Capsule-/Runtime-Tests (fokussiert) | 21 passed | 2,89 s |
| Ruff `scripts tests` | All checks passed | — |
| Capture-Suite | opt-in, zwei frühere Läufe ohne Abschluss | **nicht gezählt** |

Die 176 enthalten 11 neue Tests gegenüber der 165er-Baseline: 4 Runtime-Tests,
4 Upstream-/VIDEO.md-Tests, 2 Capsule-Adapter-Tests und 2 UI-/API-Tests.

## Reale Runtime-Nachweise

- `scripts/verify_runtime_wiring.py --providers groq --inference-provider groq`:
  Champion v1, `verified`, Chat `PONG`, 0 Fallbacks, 438,6 ms;
  `artifacts/evidence/runtime/runtime_wiring_20261204T201252Z.json`.
- `--providers nara groq`: 1 Fallback (`nara` → `groq`), `PONG`, 1661,0 ms;
  `artifacts/evidence/runtime/runtime_wiring_20261204T201258Z.json`.
- Die Evidenzdateien enthalten keine Keys (Secret-Scan vor Commit).

## Upstream / VIDEO.md

- `rea-video/out/dual_role`: `videomd.check()` → 0 Fehler; 10-Shot-Karte.
- API-Export von `what_if_slow_earth`: 6 Shots; `videomd` → `ok=true`, 0 Fehler.
- API `/api/upstream/status`: beide Submodule `pin_matches=true`,
  `license=Apache-2.0`; 18 Capsules entdeckt.
- Capsule-Upstream-Validator `art_motion.capsule`: `ok=false` mit
  reproduzierbarem Windows-Pfadfehler; kein Studio-PASS.
- Details: `UPSTREAM_INTEGRATION_REPORT.md`.

## Build und Portable

- Clean-Archive-Build: `CLEAN_BUILD_REPORT.md`; 21 Effekte und 6 Templates
  in einem leeren Checkout regeneriert, SHA256 3× OK.
- Portable-Smoke wird nach dem finalen Rebuild mit
  `scripts/smoke_portable.py` ausgeführt (Health, Runtime/Upstream-Routen,
  Projekt, 2 Clips, 12-Frame-Dissolve, echter Render, Port-Cleanup).

## Nicht abgeschlossen

- Capture-Suite (`tests/test_capture_github.py`): Playwright/Netzwerk, nicht
  als bestanden gezählt.
- Interaktive Setup-/Uninstaller-Prüfung.
- Visuelle Prüfung des nativen Edge-App-Fensters in diesem Lauf.
