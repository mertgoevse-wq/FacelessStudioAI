# Installation — Faceless Studio AI 2.7.0

## Voraussetzungen

- Windows 11 (getestet auf Windows 11 Pro, Build 26200)
- Microsoft Edge (auf Windows 11 vorinstalliert) für das App-Fenster
- FFmpeg + FFprobe im `PATH` für alle Render-Funktionen
  (getestet mit FFmpeg 9.0.2 full build, GPLv3)

## Portable

1. `FacelessStudioAI-Portable.exe` in einen beliebigen Ordner kopieren.
2. Doppelklick. Es öffnet sich ein eigenes Edge-App-Fenster mit dem Studio.
3. Beim ersten Start werden Datenbank und Renders unter
   `%LOCALAPPDATA%\FacelessStudioAI\` angelegt.

Es wird keine Python-Installation und kein Node.js benötigt.

## Setup

1. `FacelessStudioAI-Setup.exe` starten.
2. Der Self-Extractor kopiert die Anwendung nach
   `%LOCALAPPDATA%\Programs\FacelessStudioAI\` und legt eine
   Startmenü-Verknüpfung an.
3. Start über „Faceless Studio AI“ im Startmenü.
4. Deinstallation: Eintrag „Faceless Studio AI“ in
   *Einstellungen → Apps* bzw. der UninstallString in der Registry.

## Unsigned Build

Die Artefakte sind **nicht signiert** (kein Code-Signing-Zertifikat
vorhanden). Windows SmartScreen kann warnen. Prüfsummen stehen in
`SHA256SUMS.txt`.

## Daten und Zurücksetzen

| Inhalt | Pfad |
|---|---|
| Studio-Datenbank | `%LOCALAPPDATA%\FacelessStudioAI\studio_state.db` |
| Provider-Credentials | Windows DPAPI über den Provider Hub |
| Timeline-Renders | `%LOCALAPPDATA%\FacelessStudioAI\renders\` |
| Log | `%LOCALAPPDATA%\FacelessStudioAI\launcher.log` |

Zum Zurücksetzen den Ordner `%LOCALAPPDATA%\FacelessStudioAI\` sichern und
löschen. **Achtung:** Damit werden auch die gespeicherten Provider-Keys
entfernt; sie müssen im Provider Hub neu eingegeben werden.
