# Clean-Build-Report — 2.8.0 „Signal“

Stand: 05.12.2026. Der Build entstand aus einem **frischen Checkout** ohne
Projekt-venv und ohne ignorierte Vorschauen.

## Methode

```text
git archive --format=zip HEAD -o .tmp/source.zip   # HEAD = 7b0b97d6ca93…
unzip .tmp/source.zip -d .tmp/clean_src
python -m venv .tmp/buildvenv
.tmp/buildvenv/Scripts/python.exe -m pip install -r requirements-build.txt
cd .tmp/clean_src
FACELESS_SOURCE_COMMIT=7b0b97d .tmp/buildvenv/Scripts/python.exe scripts/build_windows.py
```

Der Archivbaum enthält **kein `.git`** und **keine Upstream-Submodule**.
`artifacts/effects/previews/` und `artifacts/templates/previews/` fehlten
absichtlich. Die Build-venv enthält nur `requirements-build.txt` (kein
pytest/ruff); `pip check` meldet keine Konflikte.

## Ergebnis

- Python 3.14.7, PyInstaller 6.22.3, FFmpeg 9.0.2.
- 21/21 Effekt-Vorschauen und 6/6 Template-Vorschauen plus Kontaktbogen
  wurden im Clean-Baum neu erzeugt.
- Portable, ZIP und Setup erfolgreich gebaut.
- `sha256sum -c SHA256SUMS.txt`: **3× OK**.

| Artefakt | Größe | SHA256 |
|---|---:|---|
| `FacelessStudioAI-Portable.exe` | 46.386.913 B | `e2b3fc497a0e5f442a1b5d6e12791faed56181ae4351eba5fc46d02453a55e5d` |
| `FacelessStudioAI-Portable.zip` | 46.266.556 B | `0a3cbf79a01c73f7afb1e29d9865b05715dd8eea76ddb594aa5c985111ea8e4f` |
| `FacelessStudioAI-Setup.exe` | 56.197.257 B | `316eea04b3a7cfc8664b8f819986fcb9bff850f22a671e4c5d28b07edfa7c69e` |

`BUILD_MANIFEST.json`: Version 2.8.0, Codename „Signal“, Quellcommit
`7b0b97d`, `dirty: null`, PyInstaller 6.22.3. SBOM: **34 Laufzeitpakete**,
65 Paket-Lizenzdateien, **66 Dateien** unter `dist/licenses/` (65 Texte +
README; die 2 Upstream-Lizenzen fehlen im Archiv ohne Submodule); ZIP und Setup
enthalten `licenses/`, `SBOM.json` und `THIRD_PARTY_LICENSES.md`.

## Clean-Archive-Tests

Im Archivbaum mit der Projekt-Testumgebung ausgeführt:

- **187 passed, 5 skipped** (43,26 s). Die 5 Skips sind ausschließlich die
  Upstream-Tests, weil die Submodule im `git archive` fehlen. Sie werden
  nicht als bestanden gezählt.
- Der volle Lauf im Projektbaum mit initialisierten Submodulen ist
  **193 passed**.

## Portable-Smoke auf dem Clean-Artefakt

`scripts/smoke_portable.py --exe .tmp/clean_src/dist/FacelessStudioAI-Portable.exe`:

- Health `ok`, 21 Effekte, 6 Templates, Champion v1 `verified`.
- 3 echte Assets (2 Video, 1 Audio) importiert.
- Projekt mit 12-Frame-Dissolve und Audio-Gain **−6,0 dB**.
- Render `done`: **3,6 s**, **47.231 Bytes**, Poster **3.283 Bytes**.
- Dissolve-Mittenpixel bei 1,8 s: **RGB 126/0/128**.
- Tonspur: **AAC**.
- 2 Produktionen im Manifest, **0 mit gepacktem Medium**:
  `available=false`, `url=null`, `missing_reason=media_not_packaged`.
- Port nach dem Shutdown geschlossen.

## Installer auf dem Clean-Artefakt

- `scripts/verify_installer.py --setup .tmp/clean_src/dist/FacelessStudioAI-Setup.exe`:
  **16/16 Checks true** (inkl. Lizenzen und SBOM), Uninstaller-Exit 0, Installationsordner,
  Verknüpfung und Registry-Key entfernt.
- Zusätzlich das echte Clean-`FacelessStudioAI-Setup.exe --silent` mit
  umgeleitetem Installationsordner, Startmenü und HKCU-Test-Key:
  Setup-Exit 0 **ohne Elevation**, EXE installiert, Uninstaller-Exit 0,
  Installationsordner und Registry-Key entfernt.

## Staging-Prüfung

- Im ZIP wurden keine `.git`-, `.env`-, `data/`-, Upstream-Quell- oder
  Produktionsmedien-Einträge gefunden.
- Die zwei Produktionsmanifeste bleiben ohne Medien; die API liefert keine
  toten URLs.
- Effekt-/Template-Galerien enthalten nur Manifeste und Vorschauen.

## Einordnung

Das ist ein **reproduzierbar ausführbarer**, kein byte-identischer Build.
PyInstaller und ZIP enthalten Zeitstempel; FFmpeg-generierte Vorschauen
können sich in Container-Metadaten unterscheiden. Für Byte-Identität wären
ein fixierter FFmpeg-Build, `SOURCE_DATE_EPOCH` und ein reproduzierbarer
Archiver nötig. Das wird nicht behauptet.

## Nicht durchgeführt

- Interaktive Doppelklick-Installation mit echten Dialogdialogen (der
  Silent-Lauf nutzt dasselbe Artefakt).
- Code-Signierung (kein Zertifikat).
- Visuelle Prüfung des nativen Edge-App-Fensters.
- Capsule-Provider-Generierung (nur lokale Paketgenerierung).
