# Clean-Build-Report

Stand: 04.12.2026. Belegt einen Build aus einem **frischen Checkout** ohne
ignorierte Vorschauen und **ohne Projekt-venv**. Der Build lief aus einem
`git archive` von Commit `878a466` in einer neuen CPython-3.14.7-Umgebung, in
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

Der Archivbaum enthält kein `.git` und keine Submodule. Die ignorierten
`artifacts/effects/previews/` und `artifacts/templates/previews/` fehlen
absichtlich. Die Build-venv enthielt weder das Projekt-venv noch dessen
Site-Packages.

## Ergebnis (Archiv aus Commit `878a466`)

- Preflight erkannte Python/PyInstaller, FFmpeg 9.0.2, FFprobe und 7-Zip 26.05.
- Der Build erzeugte fehlende Galerie-Assets neu:
  - 21/21 Effekt-Vorschauen,
  - 6/6 Template-Vorschauen plus Kontaktbogen,
  - jeweils mit neuem Manifest.
- PyInstaller baute die Portable-EXE erfolgreich (build-only venv).
- Portable: 46.872.711 Bytes; ZIP: 46.742.356 Bytes; Setup: 44.908.815 Bytes.
- `cd dist && sha256sum -c SHA256SUMS.txt`: Portable, ZIP und Setup jeweils **OK**.
- `BUILD_MANIFEST.json` nennt Quellcommit
  `878a4662cbc04018f0a9463825718e8c16882692` und `dirty: null`; der Commit
  wurde über `FACELESS_SOURCE_COMMIT` gesetzt, weil ein `git archive` keine
  Git-Metadaten enthält.
- SBOM: **34 Laufzeitpakete**, keine pytest/ruff/faster-whisper/av/ctranslate2/
  PyInstaller-Einträge.
- Lizenzbeilage: 65 Lizenzdatei-Referenzen, 66 Dateien unter `dist/licenses/`;
  ZIP und Setup enthalten `licenses/` sowie `SBOM.json` und
  `THIRD_PARTY_LICENSES.md`.

### SHA256

| Artefakt | SHA256 |
|---|---|
| `FacelessStudioAI-Portable.exe` | `c58e3e3f04699cc1b9a69b5beaf3ccde3dc687f969bfa2cddeb8dcfd5eef8e40` |
| `FacelessStudioAI-Portable.zip` | `a7fec53e7f771007de628fba25f957a9e8c93071f1fc910f6721f58ce79603f2` |
| `FacelessStudioAI-Setup.exe` | `feded154d176f7467f1e92860f8b0750fd3c3e154edb35dc851c10b12d93c39b` |

### Portable-Smoke auf dem Clean-Artefakt

`scripts/smoke_portable.py` mit frischem Datenordner:

- Health `ok`, 21 Effekte, 6 Templates, Champion v1 mit `verified`/2 Versuche.
- Projekt + 2 Clips + Dissolve (12 Frames) angelegt.
- Render `done`, 18.583 Bytes, über `/studio-media/...` erreichbar.
- Port nach dem Shutdown geschlossen.
- `rea_available=false`, `capsule_available=false`: Die Upstream-Quellen sind
  bewusst nicht in die Portable-EXE gebündelt; `videomd==1.2.0` bleibt für
  native Exporte verfügbar.

### Tests (separater Lauf)

- Volle Suite mit Upstream-Inhalten auf den Pins: **177 passed**
  (123,26 s).
- Frisches `git archive` aus `878a466` ohne diese Inhalte: **172 passed,
  5 skipped** (78,40 s). Die fünf Skips sind die Upstream-Tests, nicht als
  bestanden gezählt.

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
können sich ebenfalls in Container-Metadaten unterscheiden. Für
Byte-Identität wären ein fixierter FFmpeg-Build, `SOURCE_DATE_EPOCH` und ein
reproduzierbarer Archiver nötig. Das wird nicht behauptet.

`dist/` wurde aus `878a466` gebaut. Ein späterer Commit kann ausschließlich
Dokumentation ändern; das wird dann ausdrücklich als docs-only vermerkt.

## Nicht durchgeführt

- Interaktive Installation des Setup-SFX (würde die Benutzerinstallation
  verändern; der Smoke lief portable).
- Code-Signierung (kein Zertifikat vorhanden).
- Visuelle Prüfung des nativen Edge-App-Fensters in diesem Lauf.
- Capsule-Generierung (Upstream-Validator scheitert auf Windows an einem
  reproduzierbaren Pfadfehler).
