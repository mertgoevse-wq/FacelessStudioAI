# Current Project State — Faceless Studio AI 2.8.0 „Signal“

> **Datum:** 05.12.2026
>
> **Git:** `master`, lokale Commits, kein Push. Build-Quellcommit und
> Artefaktwerte stehen im erzeugten `dist/BUILD_MANIFEST.json`.
>
> **Status:** Verifizierter Windows-Release-Checkpoint; Kernmodule und echte
> Timeline implementiert, Mission nicht vollständig. Maßgeblich bleiben
> `docs/mission/REQUIREMENTS_MATRIX.md` und `PRODUCT_REALITY_MATRIX.md`.

## Release-Checkpoint

- Kanonischer Einstieg: `desktop_launcher.py`; `Start-Studio.ps1` ist ein
  dünner Wrapper; `Start-Studio.bat` und `scripts/desktop_shell.py` sind
  entfernt.
- **243 Tests grün**, 7 Netzwerktests deselektiert (`pytest tests -q`,
  05.12.2026, inkl. Storage/Kilo/QA); im frischen `git archive` ohne
  Submodule 188 passed, 5 skipped (Skips werden nicht als bestanden gezählt).
  Ruff und JavaScript-Syntax clean.
- Clean-Build aus frischem Archiv und Build-only-venv:
  - Portable/ZIP/Setup gebaut; exakte Größen und SHA256 stehen in
    `dist/BUILD_MANIFEST.json` und `SHA256SUMS.txt`.
  - `sha256sum -c` 3× OK; Build-Manifest `dirty: null`.
- Portable-Smoke auf dem Clean-Artefakt: 21 Effekte, 6 Templates, drei echte
  Assets, 12-Frame-Dissolve, −6 dB Gain, Render 3,6 s / 72.112 B,
  Mittenpixel 126/0/128, AAC, Poster 3.283 B, Port geschlossen.
- Setup: PyInstaller-Bootstrap (kein 7-Zip-SFX); 16/16 Checks im isolierten
  Pfad-Zyklus, inklusive `licenses/` (66 Dateien) und `SBOM.json`; direkter
  `--silent`-Lauf ohne Elevation installiert und deinstalliert.
- **Nicht getestet:** separater Windows-Benutzeraccount und interaktive
  Setup-Dialoge; der Test nutzt umgeleitete Pfade im aktuellen Profil.

## Technischer Stand

- **Studio:** Media Bin, Program Monitor, Timeline (Drag/Trim/Split),
  Inspector, Dissolve, Gain, Poster und Render-Receipt. Der Program Monitor
  spielt die gerenderte MP4; Vorschau und Export nutzen denselben
  FFmpeg-Pfad.
- **Timeline:** importierte Assets werden per `ffprobe` vermessen; Clips
  referenzieren Asset-IDs; Audio wird mit `adelay` an den Clipstart gesetzt;
  Dissolve blendet echte Frames und kürzt die Sequenz.
- **Grenzen:** nur Dissolve als visueller Übergang, keine Keyframes, kein
  4K, keine KI-Videogenerierung. FFmpeg/FFprobe müssen im `PATH` liegen.
- **REA/Capsule:** echte FFmpeg-Messungen und VIDEO.md-Validierung; der
  Windows-Pfadfehler wird durch einen Studio-Shim nur in-memory behoben.
  Lokale Capsule 0/0 validiert; **keine Provider-Generierung**.
- **Provider:** Champion v1 `verified`, echte Groq-Requests belegt; übrige
  Provider teilweise durch 402/403/429 blockiert. **Kilo Free** läuft anonym
  (`kilo-auto/free`), 467 Katalogmodelle / 10 Free-Modelle, PONG, SSE und JSON
  live über die Studio-API; **NVIDIA** hat einen
  lokalen 40-RPM-Scheduler, der Live-403 bleibt offen. Keine Kostenbehauptung.
- **Storage:** zentrale Verwaltung für 10 Kategorien, konfigurierbare Pfade,
  echte Laufwerkswerte, HTTP-507-Preflight vor Render/Upload und sicherer
  Preview-/Proxy-/Temp-Cleanup; Settings-UI im Provider Hub.
- **QA:** versionierter Playwright-Harness für drei Viewports und Drop;
  reproduzierbar mit `scripts/qa/studio_ui_check.py`.
- **Frontend:** dichte NLE-Oberfläche statt Demo-Karten; Runtime-Karte zeigt
  echte Produktionszahlen, Audio-Clips eine dekodierte Wellenform.

## Bekannte Einschränkungen

- Unsignierte Builds (kein Zertifikat), SmartScreen-Warnung möglich.
- Clean-Pakete enthalten keine der zwei Demo-Produktionsmedien; die
  Studio-Timeline funktioniert mit eigenen Importen.
- `tests/test_capture_github.py` ist nicht Teil des Standardlaufs.
- Natives Edge-App-Fenster und echter Windows-Explorer-Drag nicht geprüft.
- NVIDIA-Live-403; 40 RPM ist lokal getestet, keine Anbieter-Messung.
- Kein Computer-Use-, 4K- oder Character-Continuity-Pfad.
