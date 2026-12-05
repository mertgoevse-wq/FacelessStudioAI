# Test Report — Faceless Studio AI 2.8.0 „Signal“

Stand: 05.12.2026. Alle Angaben stammen aus tatsächlich ausgeführten
Kommandos. Artefaktgrößen und SHA256 stehen im separat ausgelieferten
Build-Ausgabeordner `dist/` (`BUILD_MANIFEST.json`, `SHA256SUMS.txt`), nicht
im Portable-ZIP.

## Automatisierte Tests

| Kommando | Ergebnis |
|---|---|
| `pytest tests --ignore=tests/test_capture_github.py` (Projektbaum) | **193 passed** |
| Dasselbe im frischen `git archive` ohne Submodule | **188 passed, 5 skipped** |
| `pytest tests/studio tests/timeline tests/test_build_windows.py tests/test_capsule_cinema.py` | **41 passed** |
| `ruff check scripts tests` | All checks passed |

Im Standardlauf wurden keine Tests deaktiviert oder übersprungen, um ein
PASS zu erhalten. Die 5 Skips im Clean-Archive-Lauf sind ausschließlich die
fehlenden Upstream-Submodule und werden nicht als bestanden gezählt.
`tests/test_capture_github.py` ist opt-in, wurde nicht ausgeführt und wird
hier nicht als bestanden gezählt.

## Echte Medien- und Render-Evidenz

Der Studio-Testlauf erzeugt echte Dateien mit FFmpeg und prüft Pixel und
Audio:

- Dissolve-Pixel vor/mitten/nach dem Übergang: Rot → **RGB 125/0/126** →
  Blau; Dauer 3,6 s; 12 Frames kollabiert.
- Gain: Quellton ist FFmpegs `sine` mit ca. −18 dBFS; der Render mit
  −12 dB ist messbar leiser. Der Test misst relativ, nicht gegen einen
  erfundenen Absolutwert.
- `source_in_frame`, Overlay-Spur, Still-Image und Medien-Bounds sind durch
  eigene Tests abgedeckt.
- Share-Path: Der gerenderte MP4 wird im Program Monitor abgespielt; ein
  Poster-Frame wird beim Render erzeugt.

## Portable-Smoke (gebautes Artefakt)

`scripts/smoke_portable.py --exe dist/FacelessStudioAI-Portable.exe`:

- Health OK, Version 2.8.0, Renderer `ffmpeg-timeline`, `media=true`
- 21 Effekte, 6 Templates, Champion v1 `verified`
- 3 echte Assets (rot, blau, 440-Hz-Ton) über die Roh-Upload-Route importiert
- Projekt mit 2 Videoclips, 12-Frame-Dissolve, Audio-Clip mit −6,0 dB Gain
- Render `done`: 3,6 s, 72.112 Bytes, Poster 3.283 Bytes
- Dissolve-Mittenpixel bei 1,8 s: **RGB 126/0/128**
- Tonspur: **AAC**
- Upstream im Portable erwartungsgemäß `rea_available=false`,
  `capsule_available=false`
- Produktionen: 2 Manifest-Einträge, 0 mit gepacktem Medium;
  `available=false`, `url=null`, `missing_reason=media_not_packaged`
- Port nach dem Shutdown geschlossen.

## Installer-Zyklus (isoliert)

`scripts/verify_installer.py --setup dist/FacelessStudioAI-Setup.exe` lief
mit umgeleitetem Installationsordner, Startmenü und HKCU-Test-Key. Alle
Prüfungen waren grün:

- Setup-Exit 0, Portable-EXE kopiert und > 1 MB
- `uninstall.cmd`, `version.txt` und Startmenü-Verknüpfung vorhanden
- Registry: DisplayName, DisplayVersion 2.8.0, InstallLocation,
  UninstallString
- Uninstaller-Exit 0
- Installationsordner, Verknüpfung und Registry-Key entfernt
- Keine `faceless_uninstall_*`-Temp-Reste

Der Test hat keine echte Benutzerinstallation verändert. Zusätzlich wurde
das echte Clean-Artefakt `FacelessStudioAI-Setup.exe --silent` mit denselben
umgeleiteten Zielen direkt gestartet: Exit 0, keine Elevation, Installation
und Deinstallation erfolgreich, Installationsordner und Test-Registry-Key
entfernt. Der isolierte Skript-Test und dieser direkte Lauf bestätigen
denselben Bootstrap.

## Capsule Cinema

- Pinning und Lizenz: Commit `5cae00e…`, Apache-2.0, Pin stimmt.
- Windows-Shim normalisiert nur die `read_order`-Pfade in-memory; Upstream
  bleibt unverändert.
- `art_motion` validiert mit **0 Fehlern**.
- 18 mitgelieferte Capsules: **12 sauber**, **5 nur Warnungen**,
  **1 echter Upstream-Fehler** (`x_lai_animal_fable`: production_capabilities
  nicht Teil von capabilities).
- `artifacts/capsules/studio_render_receipt.capsule` wurde mit dem gepinnten
  Creator erzeugt und mit **0 Fehlern/0 Warnungen** validiert.

## UI-Prüfung

Die neue Studio-Oberfläche wurde im Browser geladen und geprüft. Der
Screenshot `docs/mission/studio-signal-ui.png` zeigt Media Bin (4 Assets),
Program Monitor mit Poster, Timeline (4 Clips/2 Spuren/18-Frame-Dissolve)
mit echter Audio-Wellenform und den Clip-Inspector. Der Receipt-Tab und die
Runtime-Karte wurden separat im DOM geöffnet: Im lokalen Quell-Preview mit
zwei Demo-Medien `Productions 2/2 packaged`; auf dem Clean-Portable korrekt
`0/2 packaged`, weil keine Produktionsmedien im Paket liegen. Render-SHA/
Gains sichtbar, kein `undefined`, kein `(s)`. Es wurde keine vollständige
Klick-für-Klick-Regression durchgeführt.

## Nicht durchgeführt / Grenzen

- Keine KI-Videogenerierung, keine 4K-Pipeline, kein Character-Continuity-
  oder Computer-Use-Pfad.
- Keine interaktive Doppelklick-Installation mit echten Benutzerdialogen;
  der direkte Setup-Lauf nutzt dasselbe Artefakt mit Silent-Env und
  umgeleiteten Zielen.
- Keine Signatur (kein Zertifikat vorhanden).
- Capture-Suite (`tests/test_capture_github.py`) nicht ausgeführt.
- Die 5 Skips im Clean-Archive-Lauf sind die fehlenden Upstream-Submodule
  und werden nicht als bestanden gezählt.

## Clean-Archive-Build

Der finale Stand wurde per `git archive` ohne `.git`/Submodule und mit
Build-only-venv aus `requirements-build.txt` gebaut. Die exakten
Artefaktgrößen und SHA256-Werte stehen ausschließlich in
`BUILD_MANIFEST.json` und `SHA256SUMS.txt` im Build-Ausgabeordner `dist/`;
sie werden bewusst nicht in dieses mitgelieferte Dokument kopiert, damit ein
Neubau keine veralteten Angaben hinterlässt.

- `sha256sum -c`: 3× OK
- Clean-Portable-Smoke: Health OK, 3 echte Assets, 12-Frame-Dissolve,
  −6 dB Gain, Render 3,6 s / 72.112 B, RGB 126/0/128, AAC, Poster
  3.283 B, Port geschlossen
- Clean-Setup: 16/16 Checks (inkl. `licenses_installed`/`sbom_installed`);
  direkter Silent-Lauf ohne Elevation,
  Installation und vollständige Deinstallation erfolgreich
