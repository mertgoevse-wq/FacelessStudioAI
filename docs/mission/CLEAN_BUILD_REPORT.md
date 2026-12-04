# Clean-Build-Report

Stand: 04.12.2026. Belegt einen Build aus einem **frischen Checkout** ohne
ignorierte Vorschauen und **ohne Projekt-venv**. Der Build lief aus einem
`git archive` von Commit `6c5b445` in einer neu angelegten CPython-3.14.7-
Umgebung, in der ausschließlich `requirements-build.txt` installiert wurde.

## Methode

```text
git archive HEAD | tar -x -C %TEMP%/<leerer-ordner>
cd %TEMP%/<leerer-ordner>
<neue-venv>/Scripts/python.exe -m pip install -r requirements-build.txt
<neue-venv>/Scripts/python.exe -m pip install -r requirements-dev.txt
<neue-venv>/Scripts/python.exe -m pytest tests --ignore=tests/test_capture_github.py
FACELESS_SOURCE_COMMIT=<sha> <neue-venv>/Scripts/python.exe scripts/build_windows.py
```

Der Archivbaum enthält kein `.git` und keine Submodule. Die ignorierten
`artifacts/effects/previews/` und `artifacts/templates/previews/` fehlen
absichtlich. Die frische venv enthielt weder das Projekt-venv noch dessen
Site-Packages.

## Ergebnis (Archiv aus Commit `6c5b445`)

- **172 passed, 5 skipped** in 52,45 s. Die fünf Skips sind die ehrlichen
  Submodule-/Upstream-Skips; es gab keine Fehler.
- Preflight erkannte Python/PyInstaller, FFmpeg 9.0.2, FFprobe und 7-Zip 26.05.
- Der Build erzeugte fehlende Galerie-Assets neu:
  - 21/21 Effekt-Vorschauen,
  - 6/6 Template-Vorschauen plus Kontaktbogen,
  - jeweils mit neuem Manifest.
- PyInstaller baute die Portable-EXE erfolgreich.
- Portable: 45.769.203 Bytes; ZIP: 45.478.036 Bytes; Setup: 44.039.832 Bytes.
- `cd dist && sha256sum -c SHA256SUMS.txt`: Portable, ZIP und Setup jeweils **OK**.
- `BUILD_MANIFEST.json` nennt Quellcommit `6c5b4455f0d8d90984b3902255c2fb30cd0b6a1e`
  und `dirty: null`; der Commit wurde über `FACELESS_SOURCE_COMMIT` gesetzt,
  weil ein `git archive` keine Git-Metadaten enthält.
- SBOM und Drittanbieter-Lizenzübersicht liegen im `dist/` und zusätzlich im
  Portable-ZIP (`SBOM.json`, `THIRD_PARTY_LICENSES.md`, `release/THIRD_PARTY_LICENSES.txt`).

### SHA256

| Artefakt | SHA256 |
|---|---|
| `FacelessStudioAI-Portable.exe` | `af49b3c8eadd5a0043acab03fdf768ec8bca24166ac0d9589b3a4199785ddf3c` |
| `FacelessStudioAI-Portable.zip` | `42f87284a3592744bb4ab03f88acedaf49d38f356d54eda83b438fd166c849e1` |
| `FacelessStudioAI-Setup.exe` | `d45630cb1cdd01d04d379d1e524156f4a8f975f9546f0dae9308f8bf83166c70` |

### Portable-Smoke auf dem Clean-Artefakt

`scripts/smoke_portable.py` mit frischem Datenordner:

- Health `ok`, 21 Effekte, 6 Templates, Champion v1 mit `verified`/2 Versuche.
- Projekt + 2 Clips + Dissolve (12 Frames) angelegt.
- Render `done`, 18.583 Bytes, über `/studio-media/...` erreichbar.
- Port nach dem Shutdown geschlossen.
- `rea_available=false`, `capsule_available=false`: Die Upstream-Quellen sind
  bewusst nicht in die Portable-EXE gebündelt; `videomd==1.2.0` bleibt für
  native Exporte verfügbar.

## Dabei behobene Reproduzierbarkeitsfehler

Der erste Lauf in einer frischen venv deckte zwei echte Lücken auf:

1. `requirements.txt` enthielt veraltete Pins (`pillow==10.2.0`,
   `opencv-python==4.9.0.80`, alte Playwright-/Whisper-Pins), die auf
   CPython 3.14 nicht installierbar waren. Die ungenutzten Pakete wurden in
   `requirements-optional.txt` getrennt; die tatsächlich verwendeten
   Runtime-Pakete sind exakt gepinnt.
2. `opentelemetry-api` war nicht gepinnt. Die frische Installation zog 1.46.0,
   das mit der in FastAPI 0.165.1 verwendeten Telemetry-Schnittstelle bricht.
   Der verifizierte Stand ist jetzt `opentelemetry-api==1.45.3`.
3. Für die Transkriptions-Tests wurden `faster-whisper==1.2.1`,
   `av==18.0.0` und `ctranslate2==4.9.1` gepinnt; die jeweils neuesten
   `av`/`ctranslate2`-Versionen sind mit dieser faster-whisper-Version nicht
   kompatibel.

## Einordnung

Das ist ein **reproduzierbar ausführbarer**, kein byte-identischer Build.
PyInstaller und ZIP/SFX enthalten Zeitstempel; FFmpeg-generierte Vorschauen
können sich ebenfalls in Container-Metadaten unterscheiden. Für
Byte-Identität wären ein fixierter FFmpeg-Build, `SOURCE_DATE_EPOCH` und ein
reproduzierbarer Archiver nötig. Das wird nicht behauptet.

## Nicht durchgeführt

- Interaktive Installation des Setup-SFX (würde die Benutzerinstallation
  verändern; der Smoke lief portable).
- Code-Signierung (kein Zertifikat vorhanden).
- Visuelle Prüfung des nativen Edge-App-Fensters in diesem Lauf.

Die volle Suite mit Upstream-Inhalten auf den Pins bleibt separat in
`TEST_EVIDENCE.md` belegt; im Archiv ohne Submodule werden die fünf
Upstream-Tests korrekt übersprungen, nicht als bestanden gezählt.
