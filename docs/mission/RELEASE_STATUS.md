# Release Status

Stand: 04.12.2026, Build 2026-12-04T19:48:15Z (20:45 lokal). Der Build entstand aus
Commit `e2438bb`; `sha256sum -c` ist für alle drei Artefakte grün.


## Artefakte

| Datei | Status |
|---|---|
| `FacelessStudioAI-Portable.exe` | 67.387.533 B · `02b7bcd30ff933ab…` · aus `%TEMP%` getestet |
| `FacelessStudioAI-Portable.zip` | 67.022.080 B · `8058978556722699…` |
| `FacelessStudioAI-Setup.exe` | 64.768.056 B · `7765f4f46b3ded85…`; Inhalt geprüft |
| `SHA256SUMS.txt` / `BUILD_MANIFEST.json` | erzeugt; SHA256 in `dist/SHA256SUMS.txt` |

Signatur: **unsigniert**. SmartScreen kann warnen.

## Durchgeführter Release-Test (finaler Build, `%TEMP%s_release_test4`)

- Frischer Datenordner `fs_release_data4`; Health OK, Port 52990.
- Produktionsliste: 2 Einträge.
- Projekt + 2 Clips + Dissolve (12 F) + Render: `done`, 8,0 s.
- Frame bei 4,0 s zeigt „DISSOLVE 12F“ (`ship_packaged_transition.png`).
- Nach Schließen: Port geschlossen (`000`).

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
- Prüfsummen wurden mit `sha256sum -c SHA256SUMS.txt` verifiziert (3× OK).
