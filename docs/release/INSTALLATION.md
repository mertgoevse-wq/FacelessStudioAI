# Installation — Faceless Studio AI 2.8.0 „Signal“

## Voraussetzungen

- Windows 11 (getestet auf Windows 11 Pro, Build 26200)
- Microsoft Edge/WebView2 (auf Windows 11 vorinstalliert) für das App-Fenster
- FFmpeg + FFprobe im `PATH` für Import-, Vorschau- und Render-Funktionen
  (getestet mit FFmpeg 9.0.2 full build, GPLv3)

## Portable

1. `FacelessStudioAI-Portable.exe` in einen beliebigen Ordner kopieren.
2. Doppelklick. Es öffnet sich ein eigenes Edge-App-Fenster mit dem Studio.
3. Beim ersten Start werden Datenbank, Medien und Renders unter
   `%LOCALAPPDATA%\FacelessStudioAI\` angelegt.

Es wird keine Python-Installation und kein Node.js benötigt.

## Setup

1. `FacelessStudioAI-Setup.exe` starten. Der Bootstrap entpackt seinen
   Payload in ein temporäres Verzeichnis und führt den geprüften
   `install.cmd` aus.
2. Die Anwendung wird pro Benutzer nach
   `%LOCALAPPDATA%\Programs\FacelessStudioAI\` kopiert; eine
   Startmenü-Verknüpfung „Faceless Studio AI“ wird angelegt.
3. Start über „Faceless Studio AI“ im Startmenü.
4. Deinstallation: Einstellungen → Apps → „Faceless Studio AI“, oder
   `%LOCALAPPDATA%\Programs\FacelessStudioAI\uninstall.cmd` ausführen.

Der Uninstaller entfernt Installationsordner, Startmenü-Verknüpfung,
HKCU-Uninstall-Eintrag und eigene Temp-Dateien. Er läuft aus einer
Temp-Kopie, damit der Installationsordner vollständig gelöscht werden kann.

### Isolierter Test

`scripts/verify_installer.py --setup dist/FacelessStudioAI-Setup.exe`
lenkt Installationsordner, Startmenü und Registry auf einen Testpfad um und
prüft Setup, Registry-Werte, Verknüpfung, Uninstaller und vollständige
Entfernung. Es wird keine echte Benutzerinstallation verändert. Zusätzlich
wurde das echte `dist/FacelessStudioAI-Setup.exe --silent` mit denselben
umgeleiteten Zielen direkt ausgeführt: Exit 0, keine Elevation, vollständige
Deinstallation.

## Unsigned Build

Die Artefakte sind **nicht signiert** (kein Code-Signing-Zertifikat
vorhanden). Windows SmartScreen kann warnen. Prüfsummen stehen in
`SHA256SUMS.txt`, Metadaten in `BUILD_MANIFEST.json` (beide im
Build-Ausgabeordner `dist/` neben den Artefakten, nicht im ZIP).

## Daten und Zurücksetzen

| Inhalt | Pfad |
|---|---|
| Studio-Datenbank | `%LOCALAPPDATA%\FacelessStudioAI\studio_state.db` |
| Importierte Medien | `%LOCALAPPDATA%\FacelessStudioAI\media\` |
| Timeline-Renders | `%LOCALAPPDATA%\FacelessStudioAI\renders\` |
| Provider-Credentials | Windows DPAPI über den Provider Hub |
| Log | `%LOCALAPPDATA%\FacelessStudioAI\launcher.log` |

Zum Zurücksetzen den Ordner `%LOCALAPPDATA%\FacelessStudioAI\` sichern und
löschen. **Achtung:** Damit werden auch die gespeicherten Provider-Keys
entfernt; sie müssen im Provider Hub neu eingegeben werden.
