# Release Status

Stand: 04.12.2026, 20:15 UTC. Finaler Rebuild aus committetem HEAD (`4f0b0b2`).

## Artefakte

| Datei | Status |
|---|---|
| `FacelessStudioAI-Portable.exe` | 67.387.975 B, aus `%TEMP%` gestartet, frischer Datenordner, HTTP + Render geprüft |
| `FacelessStudioAI-Portable.zip` | 67.022.639 B |
| `FacelessStudioAI-Setup.exe` | 64.768.654 B; Archivinhalt geprüft (EXE, install.cmd, config, Docs) |
| `SHA256SUMS.txt` / `BUILD_MANIFEST.json` | erzeugt; SHA256 in `dist/SHA256SUMS.txt` |

Signatur: **unsigniert**. SmartScreen kann warnen.

## Durchgeführter Release-Test (finaler Build, `%TEMP%s_release_test2`)

- Frischer Datenordner `fs_release_data2`; Health OK, Port 51842.
- Produktionsliste: 2 Einträge mit gültigen URLs, beide abspielbar.
- Projekt + 2 Clips + Dissolve (12 F) + Render: `done`, 8,0 s.
- Frame bei 4,0 s zeigt den Marker „DISSOLVE 12F“ (`packaged_transition.png`).
- Nach Schließen: Port geschlossen (`000`), keine Restprozesse des Tests.

## Erster Release-Test (Build 18:56 UTC)

- Start aus separatem Verzeichnis: OK.
- `GET /api/health`, `/studio/`, `/api/templates` (6), `/api/effects` (21),
  `/api/rea` (1), Produktions-MP4 (2.505.396 Bytes): OK.
- Projekt + Clip + Render (3,0 s) in der gefrorenen App: OK.
- Render-MP4 über `/studio-media/...` herunterladbar: OK.
- Fenster geschlossen → Launcher beendet, Port geschlossen, keine
  Restprozesse.

## Bekannte Release-Lücken

- **Keine Provider-Credentials im Build** (bewusst): Keys müssen in der
  Installation neu eingegeben werden.
- **FFmpeg/FFprobe nicht gebündelt** (GPLv3-Build), Voraussetzung im PATH.
- **Setup nicht interaktiv installiert** (keine synthetische Eingabe in
  native Dialoge). Der Self-Extractor-Inhalt ist geprüft.
- Native Edge-App-Fenster wurden nicht per Screenshot dokumentiert.
- Der Build ist erst dann der getestete Stand, wenn der finale Rebuild aus
  dem committeten HEAD stammt und erneut gestartet wurde.
