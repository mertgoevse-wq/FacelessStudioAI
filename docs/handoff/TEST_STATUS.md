# Test Status — Faceless Studio AI 2.8.0

Stand: 05.12.2026. Maßgeblich ist `docs/mission/TEST_EVIDENCE.md`.

## Verifiziert

- **Python-Suite:** **308 passed**, 0 failed, 7 network-deselected
  (`pytest tests -q`, 05.12.2026; inkl. strikter 0-EUR-Policy,
  Fähigkeiten-Probe, Storage, Kilo-Free und QA-Harness).
- **Frisches `git archive` ohne Submodule:** **188 passed, 5 skipped**,
  0 failed. Die 5 Skips sind ausschließlich fehlende
  Upstream-Tests und werden nicht als bestanden gezählt.
- **Fokussierte Medien-/Timeline-Suite:** 41 passed.
- **Ruff:** `ruff check scripts tests` → All checks passed.
- **JavaScript:** `node --check web/studio/app.js` und die extrahierte
  Provider-UI (`web/providers/index.html`) sauber.
- **Clean-Build:** neue CPython-3.14.7-venv, `requirements-build.txt`;
  21/21 Effekt- und 6/6 Template-Vorschauen; Portable/ZIP/Setup SHA256 3× OK.
- **Portable-Smoke:** Health, 21 Effekte, 6 Templates, Champion v1/verified,
  drei echte Assets, 12-Frame-Dissolve, −6 dB Gain, Render `done`
  (72.112 Bytes, 3,6 s), Mittenpixel 126/0/128, AAC, Poster 3.283 Bytes,
  Port geschlossen.
- **Setup/Uninstaller:** 16/16 Checks im isolierten Pfad-Zyklus, inklusive
  installierter Lizenzdatei(en) und `SBOM.json`; der Check verlangt mindestens
  eine `LICENSE*`-Datei, nicht die Anzahl. Die 66 Lizenzdateien sind separat
  in `dist/licenses/` und im ZIP belegt. Direkter `--silent`-Lauf ohne
  Elevation.
- **Studio-UI:** Screenshot 1600×900 plus Playwright: Receipt-Tab öffnet,
  Runtime `2/2 packaged` (lokaler Quell-Preview), Render-SHA sichtbar,
  kein `undefined`/`(s)`, echte Audio-Wellenform vorhanden. Auf dem
  Clean-Portable korrekt `0/2 packaged`.
- **Multi-Viewport-UI:** 1280×720, 1366×768 und 1920×1080 ohne
  Seitenüberlauf; Clip-Drag 0 → 13/11/6 Frames, Trim 60 → 51/53/56 Frames,
  Split 4 → 5 Clips, Reload mit persistierten Werten; 0 Konsolenfehler
  (05.12.2026).
- **Live-8080:** Rollenmatrix HTTP 200 mit 12 Rollen, 11 Providern und
  121.303 Zuordnungen; Casting-Panel und Assisted-Flow-Handoff im laufenden
  App-Fenster bedient. Echter paralleler Draft mit fünf Rollen über NVIDIA NIM
  und Pollinations, persistiert, alle `cost_status=free`; beide Paare zeitlich
  überlappend. Der erste Versuch brach nach zwei Ergebnissen ab, der Retry
  bestand alle fünf.
- **Media-Drag&Drop:** bei allen drei Größen synthetisches `DataTransfer`
  mit echten MP4-Bytes; Asset-Zähler 4 → 5 → 6 → 7, ffprobe 2,0 s /
  320×180 / 30 fps, 0 Konsolenfehler. Ein echter OS-Dateimanager-Drag ist
  nicht geprüft.
- **Capsule:** Shim für `art_motion` 0 Fehler; lokale
  `studio_render_receipt.capsule` 0 Fehler/0 Warnungen.
- **Storage:** 18 Manager- + 8 API-Tests; echte Laufwerkswerte, Preflight,
  HTTP 507 vor Render/Upload, 411 ohne Content-Length, 409 bis Neustart nach
  Pfadwechsel und bei einem Body größer als die deklarierte Länge. Cleanup nur
  unter `<root>/.faceless-studio/cache` oder in einem markierten, vorher leeren
  externen Cache. Settings-UI bei 1280×720 im echten Server,
  0 Konsolenfehler, kein Überlauf.
- **Kilo Free:** anonym ohne Key live; 468 Katalogmodelle, 16 freie Modelle,
  `kilo-auto/free`, Alias-Normalisierung, PONG, Streaming 9 SSE-Events
  (`done`, `cost=0`) und JSON `{"status":"ok"}`; bezahlte Modelle werden
  lokal vor dem Request mit 401 abgewiesen.
- **Strikte 0-EUR-Policy:** unbekannte Preise ohne Provider-Opt-in blockiert,
  bekannte Preise immer blockiert, automatische Fallbacks nur free/local;
  Chat/Inferenz/Stream/JSON/Probe teilen `ProviderRuntime` und `CostPolicy`.
- **Kilo-Fähigkeiten:** 8/16 live getestet; 6× Text unterstützt, 5× davon
  auch JSON; 1× Toolcall-only ehrlich `unsupported`; 1× Text (429) und
  1× JSON (Reasoning-Limit) `unverified`; UI zeigt die Status getrennt und
  ohne Konsolenfehler bei 1280×720. Evidenz:
  `docs/mission/kilo-free-capability-sample-2026-12-05.json`.
- **QA-Harness:** `scripts/qa/studio_ui_check.py` + `make_fixtures.py` +
  5 Contract-Tests; leerer Datenordner, drei Viewports + Drop, Exit 0.

## Nicht verifiziert / nicht gezählt

- **Playwright-Capture-Suite:** opt-in, ohne Abschluss; nicht als bestanden
  gezählt.
- **Separater Windows-Benutzeraccount:** nicht getestet. Der Installer-Test
  isoliert Installations-, Startmenü- und HKCU-Pfade im aktuellen Profil.
- **Interaktive Setup-/Uninstaller-Dialoge:** nicht getestet; nur direkter
  Silent-Lauf.
- **Dissolve, Undo/Redo, Recovery:** in der Multi-Viewport-Runde nicht
  erneut geprüft; Layout, Clip-Drag, Trim, Split, Reload und der
  synthetische Media-Drop sind für 1280×720/1366×768/1920×1080 verifiziert
  (`VISUAL_QA.md`) und über den Harness reproduzierbar.
- **NVIDIA live:** weiter 403; die 40-RPM-Grenze ist lokal getestet, nicht
  beim Anbieter. Natives Edge-Fenster und echter Explorer-Drag offen.
- **Storage externe Laufwerke:** Pfadwechsel/Neustart-Remount nicht geprüft.
- **Capsule-Provider-Generierung:** nicht ausgeführt; nur lokale
  Paketgenerierung.
