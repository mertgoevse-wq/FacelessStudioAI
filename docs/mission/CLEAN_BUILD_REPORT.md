# Clean-Build-Report

Stand: 04.12.2026. Belegt einen Build aus einem **frischen Checkout** ohne
ignorierte Vorschauen.

## Methode

```text
git archive HEAD | tar -x -C %TEMP%/<leerer-order>
cd %TEMP%/<leerer-order>
<projekt>/.venv/Scripts/python.exe scripts/build_windows.py
```

Der Archivbaum enthielt 311 getrackte Dateien. Die ignorierten
`artifacts/effects/previews/` und `artifacts/templates/previews/` fehlten
absichtlich.

## Ergebnis (Archiv aus Commit `61be43b`)

- Preflight erkannte Python/PyInstaller, FFmpeg 9.0.2, FFprobe und 7-Zip 26.05.
- Der Build erzeugte fehlende Galerie-Assets neu:
  - 21/21 Effekt-Vorschauen,
  - 6/6 Template-Vorschauen plus Kontaktbogen,
  - jeweils mit neuem Manifest.
- PyInstaller baute die Portable-EXE erfolgreich.
- Portable: 45.949.568 Bytes; ZIP: 45.565.852 Bytes; Setup: 44.573.844 Bytes.
- `sha256sum -c dist/SHA256SUMS.txt`: Portable, ZIP und Setup jeweils **OK**.
- Der Build brach nicht wegen fehlender `artifacts/productions/` ab; die
  gebündelten Produktionsmedien bleiben optional.
- Portable-Smoke auf diesem Clean-Artefakt: Health, 21 Effekte, 6 Templates,
  Projekt + 2 Clips + Dissolve + Render OK, Port geschlossen.

Hinweis: Ein `git archive` enthält kein `.git`. Der Build darf deshalb nicht
in ein übergeordnetes Benutzer-Repository hineinlaufen; `_source_state()`
prüft den Build-Root und schreibt ohne Git-Metadaten `commit=null`. Für eine
Zuordnung kann `FACELESS_SOURCE_COMMIT` gesetzt werden.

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

Der Portable-Smoke-Test wird separat in `TEST_EVIDENCE.md` und im
Abschlussbericht mit dem tatsächlich gebauten Artefakt belegt.
