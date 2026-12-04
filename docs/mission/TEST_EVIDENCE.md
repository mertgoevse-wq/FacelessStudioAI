# Test Evidence

Alle Kommandos mit `PYTHONPATH=".;scripts"` und `PYTHONIOENCODING=utf-8`.
Die Zahlen sind aus tatsächlich ausgeführten Läufen, nicht aus früheren
Berichten übernommen.

## Automatisierte Suite

| Lauf | Umgebung | Ergebnis | Zeit |
|---|---|---|---|
| Volle Suite ohne Capture, mit Upstream-Inhalten auf den Pins | Projekt-venv, finaler Stand | **177 passed** | 29,63 s |
| Volle Suite ohne Capture, **ohne Upstream-Inhalte** | `git archive` aus dem Release-Commit | **172 passed, 5 skipped** | 25,77 s |
| Ruff `scripts tests` | Projekt-venv | All checks passed | — |
| Capture-Suite | opt-in, Playwright/Netzwerk | zwei frühere Läufe ohne Abschluss | **nicht gezählt** |

Die Differenz zwischen 177 und 172 sind ausschließlich die fünf ehrlichen
Skips für nicht initialisierte Submodule. Es gibt in beiden Läufen keine
Fehler. Die 177 enthalten 12 neue Tests gegenüber der 165er-Baseline:
4 Runtime-Tests, 4 Upstream-/VIDEO.md-Tests, 3 Capsule-Adapter-Tests und
1 zusätzlicher Status-/UI-Test.

## Frische Umgebung und Clean-Build

- Neue CPython-3.14.7-venv, nur `requirements-build.txt` installiert;
  `pip check` ohne Befund. Kein pytest/ruff in der Build-venv.
- Archiv aus `git archive HEAD` (Release-Commit `c2cc9ef`), ohne `.git` und
  ohne Upstream-Inhalte.
- Build erfolgreich; 21/21 Effekt- und 6/6 Template-Vorschauen regeneriert.
- Portable 38.851.249 B, ZIP 38.717.451 B, Setup 37.918.240 B;
  `sha256sum -c` 3× OK.
- SBOM: 34 Laufzeitpakete, keine Dev-/Build-Pakete; 66 Lizenzdateien unter
  `dist/licenses/`, zusätzlich in ZIP und Setup.
- Details und Artefakt-Hashes: `CLEAN_BUILD_REPORT.md`.

## Reale Runtime-Nachweise

- `scripts/verify_runtime_wiring.py --providers groq --inference-provider groq`:
  Champion v1, `verified`, Chat `PONG`, 0 Fallbacks, 438,6 ms;
  `artifacts/evidence/runtime/runtime_wiring_20261204T201252Z.json`.
- `--providers nara groq`: 1 Fallback (`nara` → `groq`), `PONG`, 1661,0 ms;
  `artifacts/evidence/runtime/runtime_wiring_20261204T201258Z.json`.
- Die Evidenzdateien enthalten keine Keys (Secret-Scan vor Commit).
- Der Portable-Smoke auf dem Clean-Artefakt bestätigt Champion v1
  (`verified`, max. 2 Versuche), 2 Produktions-Manifeste mit 0 gepackten
  Medien (keine toten URLs), Projekt + 2 Clips + Dissolve (12 Frames) und
  einen echten Render `done` mit 18.583 Bytes.

## Upstream / VIDEO.md

- `rea-video/out/dual_role`: `videomd.check()` → 0 Fehler; 10-Shot-Karte.
- API-Export von `what_if_slow_earth`: 6 Shots; `videomd` → `ok=true`, 0 Fehler.
- API `/api/upstream/status`: beide Submodule `pin_matches=true`,
  `license=Apache-2.0`; 18 Capsules entdeckt.
- Capsule-Upstream-Validator `art_motion.capsule`: `ok=false` mit
  reproduzierbarem Windows-Pfadfehler
  (`recipe not listed in read_order: recipes\audio.md`); kein Studio-PASS.
- Details: `UPSTREAM_INTEGRATION_REPORT.md`.

## Portable-Smoke

- `scripts/smoke_portable.py --exe dist/FacelessStudioAI-Portable.exe
  --data-dir <frisches Verzeichnis>`:
  Health `ok`, 21 Effekte, 6 Templates, Champion v1 `verified`, Projekt +
  2 Clips + Dissolve 12 F, Render `done` (18.583 Bytes), Port geschlossen.
- Der Lauf erfolgte gegen das aus dem frischen Archiv gebaute Artefakt, nicht
  gegen die alte Projekt-Dist.

## Nicht abgeschlossen

- Capture-Suite (`tests/test_capture_github.py`): Playwright/Netzwerk, nicht
  als bestanden gezählt.
- Interaktive Setup-/Uninstaller-Prüfung (würde die Benutzerinstallation
  verändern).
- Visuelle Prüfung des nativen Edge-App-Fensters in diesem Lauf.
- Capsule-Generierung mit autorisierten Providern (Upstream-Validator meldet
  auf Windows einen reproduzierbaren Pfadfehler).
