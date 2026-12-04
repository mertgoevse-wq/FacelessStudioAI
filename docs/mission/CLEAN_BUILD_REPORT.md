# Clean-Build-Report

Stand: 04.12.2026. Belegt einen Build aus einem **frischen Checkout** ohne
ignorierte Vorschauen und **ohne Projekt-venv**. Der Build lief aus einem
`git archive` von Commit `c2cc9ef` in einer neuen CPython-3.14.7-Umgebung, in
der ausschließlich `requirements-build.txt` installiert wurde. Die
Test-Suite wurde separat in einer Entwicklungs-Umgebung ausgeführt; die
Build-venv enthält bewusst kein pytest/ruff.

## Methode

```text
git archive HEAD | tar -x -C %TEMP%/<leerer-ordner>
cd %TEMP%/<leerer-ordner>
<neue-venv>/Scripts/python.exe -m pip install -r requirements-build.txt
FACELESS_SOURCE_COMMIT=<sha> <neue-venv>/Scripts/python.exe scripts/build_windows.py
```

Der Archivbaum enthält kein `.git` und keine Upstream-Inhalte. Die ignorierten
`artifacts/effects/previews/` und `artifacts/templates/previews/` fehlen
absichtlich. Die Build-venv enthielt weder das Projekt-venv noch dessen
Site-Packages.

## Ergebnis (Archiv aus Commit `c2cc9ef`)

- Preflight erkannte Python/PyInstaller, FFmpeg 9.0.2, FFprobe und 7-Zip 26.05.
- Der Build erzeugte fehlende Galerie-Assets neu:
  - 21/21 Effekt-Vorschauen,
  - 6/6 Template-Vorschauen plus Kontaktbogen,
  - jeweils mit neuem Manifest.
- PyInstaller baute die Portable-EXE erfolgreich (build-only venv).
- Portable: 38.851.249 Bytes; ZIP: 38.717.451 Bytes; Setup: 37.918.240 Bytes.
- `cd dist && sha256sum -c SHA256SUMS.txt`: Portable, ZIP und Setup jeweils **OK**.
- `BUILD_MANIFEST.json` nennt Quellcommit
  `c2cc9ef18faf14e75b0d6db390a10a196831b748` und `dirty: null`; der Commit
  wurde über `FACELESS_SOURCE_COMMIT` gesetzt, weil ein `git archive` keine
  Git-Metadaten enthält.
- SBOM: **34 Laufzeitpakete**, keine pytest/ruff/faster-whisper/av/ctranslate2/
  PyInstaller-Einträge. `pypiwin32` ist explizit als pywin32-Wrapper gelabelt.
- Lizenzbeilage: 65 Lizenzdatei-Referenzen, 66 Dateien unter `dist/licenses/`;
  ZIP und Setup enthalten `licenses/` sowie `SBOM.json` und
  `THIRD_PARTY_LICENSES.md`.

### SHA256

| Artefakt | SHA256 |
|---|---|
| `FacelessStudioAI-Portable.exe` | `f06d3b69eb38ecd7df6018dfb5e4604b5a172fa7caa2b9e5f1f77fef6f375f7c` |
| `FacelessStudioAI-Portable.zip` | `b0a07880b5112e58423053fc4fe03558522c1bb2b67b4849a496e6bade2b7713` |
| `FacelessStudioAI-Setup.exe` | `aa4a90721d77ee6446a7726c0a6b353bcc2f5e0ca48d6b930c485031c4740b97` |

### Portable-Smoke auf dem Clean-Artefakt

`scripts/smoke_portable.py` mit frischem Datenordner:

- Health `ok`, 21 Effekte, 6 Templates, Champion v1 mit `verified`/2 Versuche.
- 2 Produktionen im Manifest; **0 davon mit gepacktem Medium**, daher keine
  toten URLs: `available=false`, `url=null`, `missing_reason=media_not_packaged`.
- Projekt + 2 Clips + Dissolve (12 Frames) angelegt.
- Render `done`, 18.583 Bytes, über `/studio-media/...` erreichbar.
- Port nach dem Shutdown geschlossen.
- `rea_available=false`, `capsule_available=false`: Die Upstream-Quellen sind
  bewusst nicht in die Portable-EXE gebündelt; `videomd==1.2.0` bleibt für
  native Exporte verfügbar.

### Tests (separater Lauf)

- Volle Suite mit Upstream-Inhalten auf den Pins: **177 passed**
  (29,63 s).
- Frisches `git archive` aus dem Release-Commit ohne diese Inhalte:
  **172 passed, 5 skipped** (25,77 s). Die fünf Skips sind die Upstream-Tests,
  nicht als bestanden gezählt.

## Release-Staging

- Nur **committete** `artifacts/rea`- und `artifacts/productions`-Dateien
  werden gestaged; lokale ignorierte Produktionsvideos und Analysen bleiben
  draußen. `FACELESS_INCLUDE_PRODUCTION_MEDIA=1` ist der explizite Opt-in für
  private Builds.
- Effekt-/Template-Galerien werden auf Manifeste und `previews/` beschränkt;
  lokale Source-Plates werden nicht mitkopiert.
- Die Portable-EXE enthält die Laufzeit-Lizenztexte; ZIP/Setup legen sie
  zusätzlich unter `licenses/` ab.

## Einordnung

Das ist ein **reproduzierbar ausführbarer**, kein byte-identischer Build.
PyInstaller und ZIP/SFX enthalten Zeitstempel; FFmpeg-generierte Vorschauen
können sich in Container-Metadaten und Dateigröße unterscheiden. Für
Byte-Identität wären ein fixierter FFmpeg-Build, `SOURCE_DATE_EPOCH` und ein
reproduzierbarer Archiver nötig. Das wird nicht behauptet.

`dist/` wurde aus `c2cc9ef` gebaut. Der nachfolgende Dokumentations-Commit
ändert nur Berichte, nicht die ausgelieferten Binärdateien.

## Nicht durchgeführt

- Interaktive Installation des Setup-SFX (würde die Benutzerinstallation
  verändern; der Smoke lief portable).
- Code-Signierung (kein Zertifikat vorhanden).
- Visuelle Prüfung des nativen Edge-App-Fensters in diesem Lauf.
- Capsule-Generierung (Upstream-Validator scheitert auf Windows an einem
  reproduzierbaren Pfadfehler).
