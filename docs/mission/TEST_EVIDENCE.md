# Test Evidence — 2.8.0 „Signal“

Alle Kommandos mit `PYTHONPATH=".;scripts"` und
`PYTHONIOENCODING=utf-8` im Projekt-venv. Zahlen aus tatsächlich
ausgeführten Läufen.

## Automatisierte Suite

| Lauf | Ergebnis | Zeit |
|---|---|---|
| `pytest tests --ignore=tests/test_capture_github.py` | **193 passed**, 0 skipped | 42,58 s |
| `pytest tests/studio tests/timeline tests/test_build_windows.py tests/test_capsule_cinema.py` | **41 passed** | 11,10 s |
| `pytest tests/studio/test_media_render.py` | **7 passed** | 6,93 s |
| `ruff check scripts tests` | All checks passed | — |

Die volle Suite enthält die 5 Upstream-Tests, weil die Submodule lokal
initialisiert sind. Im frischen `git archive` ohne Submodule:
**188 passed, 5 skipped** (43,87 s); die Skips werden nicht als bestanden
gezählt. Die Capture-Suite ist opt-in und wurde nicht ausgeführt.

## Echte Medien-/Render-Evidenz

- Dissolve: Rot → **RGB 125/0/126** → Blau; Dauer 3,6 s; 12 Frames
  kollabiert.
- Gain: `sine`-Quelle ca. −18 dBFS; −12-dB-Render messbar leiser.
- Audio-Clip an Frame 30: erste 0,6 s **< −55 dB**, ab 1,2 s **> −40 dB**
  (echter `adelay`-Test, nicht nur ein Planfeld).
- Source-In, Overlay-Spur, Still-Image und Bounds: eigene Tests.
- Program Monitor spielt den gerenderten MP4; Poster wird erzeugt.
- Portable-Smoke auf `dist/FacelessStudioAI-Portable.exe`: Health OK,
  21 Effekte, 6 Templates, 3 echte Assets, 12-Frame-Dissolve, −6 dB Gain,
  Render **done** 3,6 s / **72.112 B**, Mittenpixel **126/0/128**, **AAC**,
  Poster **3.283 B**, Port geschlossen.
- Clean-Release: 2 Produktions-Manifeste, 0 gepackte Medien,
  `available=false`/`url=null`/`missing_reason=media_not_packaged`.

## Installer

- `scripts/verify_installer.py --setup dist/FacelessStudioAI-Setup.exe`:
  **16/16 Checks** grün, inkl. `licenses_installed`, `sbom_installed`,
  Uninstaller-Exit 0, Installationsordner, Verknüpfung und Registry-Key
  entfernt, keine Temp-Reste.
- Zusätzlich echtes `dist/FacelessStudioAI-Setup.exe --silent` mit
  umgeleitetem Installationsordner, Startmenü und HKCU-Test-Key:
  Exit 0 ohne Elevation, Installation erfolgreich, Uninstaller Exit 0,
  Installationsordner und Registry-Key entfernt.
- Eine interaktive Doppelklick-Installation mit echten Dialogen wurde nicht
  ausgeführt.

## Capsule

- `art_motion`: **0 Fehler** nach Windows-Pfad-Shim (nur in-memory).
- 18 Upstream-Capsules: **12 sauber**, **5 nur Warnungen**, **1 echter
  Fehler** (`x_lai_animal_fable`, Capability-Subset).
- `artifacts/capsules/studio_render_receipt.capsule`: Creator Exit 0,
  Validator **0 Fehler/0 Warnungen**.

## UI

- `docs/mission/studio-signal-ui.png` (1600×900): Media Bin, Monitor mit
  Poster, Timeline mit Dissolve und echter Audio-Wellenform, Clip-Inspector.
- Receipt/Runtime separat im DOM: Quell-Preview mit zwei Demo-Medien
  `Productions 2/2 packaged`; Clean-Portable korrekt `0/2 packaged`
  (`media_not_packaged`). Gains/Render-SHA sichtbar, kein `undefined`,
  kein `(s)`.
- Keine vollständige Klick-für-Klick- oder Multi-Viewport-Prüfung.

## Clean-Archive-Build

Commit `d407021`, entpackt ohne `.git`/Submodule, Build-only-venv:
Portable 42.141.558 B (`a4623ad3…`), ZIP 42.020.815 B (`d291be90…`),
Setup 51.952.447 B (`48fbb4c6…`); `sha256sum -c` 3× OK. Clean-Portable-
Smoke und Clean-Setup-Zyklus wie oben, mit denselben Ergebnissen.

## Offen

- Interaktive Installer-Dialoge.
- Capture-Suite.
- Capsule-Provider-Generierung (nur lokale Paketgenerierung belegt).
