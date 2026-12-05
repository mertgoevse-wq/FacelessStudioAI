# Clean-Build-Report — 2.8.0 „Signal“

Stand: 05.12.2026. Der Build entstand aus einem **frischen Checkout** ohne
Projekt-venv und ohne ignorierte Vorschauen.

## Methode

```text
git archive --format=zip HEAD -o .tmp/source.zip   # HEAD = eb5e039
unzip .tmp/source.zip -d .tmp/clean_src
python -m venv .tmp/buildvenv
.tmp/buildvenv/Scripts/python.exe -m pip install -r requirements-build.txt
cd .tmp/clean_src
FACELESS_SOURCE_COMMIT=eb5e039 .tmp/buildvenv/Scripts/python.exe scripts/build_windows.py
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
| `FacelessStudioAI-Portable.exe` | 45.303.875 B | `94a08de84a80023c48b0a7e317454a88d19b36e638a3e1dfcd02a7dd73598334` |
| `FacelessStudioAI-Portable.zip` | 45.185.459 B | `086a27c3f209a765db9f7fa8de02a6cb49e21d5e270dda12d5d811120b1b39b1` |
| `FacelessStudioAI-Setup.exe` | 55.116.142 B | `a7893a370a77c4bea9050f3f9671ff85084b51f693ad0f36714dbe16b0b413b2` |

`BUILD_MANIFEST.json`: Version 2.8.0, Codename „Signal“, Quellcommit
`eb5e039`, `dirty: null`, PyInstaller 6.22.3. SBOM: **34 Laufzeitpakete**,
65 Paket-Lizenzdateien, **66 Dateien** unter `dist/licenses/` (65 Texte +
README; die 2 Upstream-Lizenzen fehlen im Archiv ohne Submodule); ZIP und Setup
enthalten `licenses/`, `SBOM.json` und `THIRD_PARTY_LICENSES.md`.

## Clean-Archive-Tests

Im Archivbaum mit der Projekt-Testumgebung ausgeführt:

- **188 passed, 5 skipped** (45,47 s). Die 5 Skips sind ausschließlich die
  Upstream-Tests, weil die Submodule im `git archive` fehlen. Sie werden
  nicht als bestanden gezählt.
- Der volle Lauf im Projektbaum mit initialisierten Submodulen ist
  **193 passed**.

## Portable-Smoke auf dem Clean-Artefakt

`scripts/smoke_portable.py --exe .tmp/clean_src/dist/FacelessStudioAI-Portable.exe`:

- Health `ok`, 21 Effekte, 6 Templates, Champion v1 `verified`.
- 3 echte Assets (2 Video, 1 Audio) importiert.
- Projekt mit 12-Frame-Dissolve und Audio-Gain **−6,0 dB**.
- Render `done`: **3,6 s**, **72.112 Bytes**, Poster **3.283 Bytes**.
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
