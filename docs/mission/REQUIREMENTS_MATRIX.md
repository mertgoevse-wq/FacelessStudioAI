# Requirements Matrix

Statuswerte: NOT STARTED · IN PROGRESS · IMPLEMENTED · INTEGRATED · VERIFIED ·
PARTIAL · MOCK ONLY · BLOCKED · FAILED.

`IMPLEMENTED` bedeutet Code vorhanden, nicht geprüft. `VERIFIED` bedeutet:
tatsächlich ausgeführt und mit Pfad/Log belegt.

| ID | Prio | Anforderung | Status | Nachweis / Einschränkung |
|---|---|---|---|---|
| R-01 | P0 | Repository konsolidieren, Dead Code prüfen | PARTIAL | Launcher-Duplikate entfernt; Ruff grün; weitere Altlasten nicht massenhaft gelöscht |
| R-02 | P0 | 9 cc-Provider sicher migrieren | VERIFIED | 9/9 DPAPI-Import, Report ohne Secrets |
| R-03 | P0 | Provider-Verbindungen real testen | PARTIAL | 3/9 Chat OK; NVIDIA 403, 3×402, 403 Consent, 429 |
| R-04 | P0 | Rate-Limiter/Queue/Circuit Breaker | IMPLEMENTED | `providers/orchestrator.py`, Tests; 840 RPM unverifiziert |
| R-05 | P1 | Lokale Modelle erkennen/benchmarken | BLOCKED | Ollama ohne Modelle, LM Studio nur TTS |
| R-06 | P0 | Desktop-App tatsächlich starten | VERIFIED | Portable-EXE mit frischem Datenordner und `FACELESS_HEADLESS`; Edge-App-Fenster nicht erneut visuell geprüft |
| R-07 | P0 | Projekte/Timeline persistent bearbeiten | VERIFIED | SQLite + HTTP + UI-Klicks, Revisionen |
| R-08 | P0 | Timeline real rendern | VERIFIED | 8,0-s-MP4 aus 2 Clips, in Vorschau abgespielt |
| R-09 | P0 | Sichtbare Agentenarbeit | PARTIAL | echte Server-Events; keine OS-Cursor/Automation |
| R-10 | P0 | REA-Analyse | INTEGRATED | echte FFmpeg-Messungen an 2 Filmen, API/UI + VIDEO.md |
| R-11 | P1 | Upstream rea-video/capsule-cinema | PARTIAL | Submodule gepinnt, Apache-2.0 geprüft, Adapter + echte Validatoren; Capsule-Generierung nicht ausgeführt |
| R-12 | P1 | VIDEO.md Import/Export | VERIFIED | nativer Export nach VIDEO.md v1, 6-Shot-Paket mit `videomd==1.2.0` validiert |
| R-13 | P0 | Effects Studio mit echten Previews | PARTIAL | 21 Vorschauen + Galerie; kein Parameter-Inspector |
| R-14 | P0 | Template-Marketplace | VERIFIED | 6 Vorschauen + Kontaktbogen + Galerie |
| R-15 | P0 | Premium-Commercial | VERIFIED | 16,708 s, 3 Frames geprüft |
| R-16 | P0 | What-if-Doku ~120 s | VERIFIED | 120,208 s, 6 Shots, 4 Frames geprüft |
| R-17 | P1 | REA-Rekonstruktion als neuer Film | NOT STARTED | Blueprint existiert, kein Generator |
| R-18 | P1 | Remotion/Blender-Explainer | NOT STARTED | nur FFmpeg-Templates |
| R-19 | P2 | Character Continuity | NOT STARTED | — |
| R-20 | P1 | Studio Gym Tasks | VERIFIED | 12/12 verified, 10/12 direct |
| R-21 | P1 | Demonstrationen + Dataset | VERIFIED | 28 validiert, 12 abgelehnt, 16/3/9 Splits |
| R-22 | P1 | Champion-Challenger + Rollback | VERIFIED | Champion v1 = verified, Audit vorhanden |
| R-23 | P2 | Fine-Tuning | NOT STARTED | Hardware/Lizenz; nicht behauptet |
| R-24 | P1 | Computer Use / UI-Automation | PARTIAL | Browser-Klicks auf echter App; keine OS-Eingaben |
| R-25 | P1 | Professionelles Design | IMPLEMENTED | Dark UI, responsive; 4 Fehler behoben |
| R-26 | P0 | Windows-Release | VERIFIED | Clean-Archive-Build + Portable/ZIP/Setup, SHA256 OK; Setup nicht interaktiv installiert |
| R-27 | P0 | Secret-Sicherheit | VERIFIED | DPAPI, keine Keys in Reports; Scan vor Commit |
| R-28 | P0 | Vollständige Test-Baseline | VERIFIED | 176 automatisierte Tests grün; Capture-Suite opt-in, weiterhin ohne Abschluss |
| R-29 | P0 | Mission-Control-Dokumente | IMPLEMENTED | dieser Ordner inkl. RELEASE_STATUS |
| R-30 | P2 | Google AI Pro / Flow | NOT STARTED | keine verifizierte API |

## Bewusst nicht als erledigt markiert

- „Autonome Multi-Agent-Produktion“ im Sinne sichtbarer paralleler Cursor.
- KI-Videogenerierung, 4K, Charakterkonsistenz, Musik.
- Vollständige generative Capsule-Produktion (Adapter/Validierung vorhanden).
- Fine-Tuning von Modellgewichten.

## Detailnachweise je Anforderung

| ID | Abhängigkeiten | Integration | Teststatus | Commit | Verbleibende Einschränkung |
|---|---|---|---|---|---|
| R-01 | — | Repository | Ruff, Import-Smoke | a301292 | keine Massenlöschung; `rea-video/` ist Gitlink ohne `.gitmodules` |
| R-02 | — | Provider Hub / DPAPI | Import-Report 9/9 | aaf19c1 | Keys nicht im Release-Build |
| R-03 | R-02 | Provider Hub | Live-Probes 3/9 OK | aaf19c1 | NVIDIA 403, 402/429 bei vier Anbietern |
| R-04 | R-02 | Runtime | Unit-Tests + echte Requests | f73ec60 | 840 RPM/provider limits weiter unverifiziert |
| R-05 | — | — | keine | — | Ollama ohne Modelle, LM Studio nur TTS |
| R-06 | R-26 | Desktop-Launcher | HTTP + Screenshots | a797527 | natives Fenster nicht gescreenshottet |
| R-07 | — | API/UI/Runtime | 16 Studio-Tests + UI | 6e77b3d | kein Undo/Redo, kein Drag&Drop |
| R-08 | R-07 | API/Renderer | Render 8,0 s + Frame | 6e77b3d | stumm, Karten, 1280×720 |
| R-09 | R-07 | Studio-UI/Events | Event-Feed geprüft | 6e77b3d | keine OS-Cursor, keine UI-Automation |
| R-10 | — | API/UI | 6 REA-Tests + 2 Filme | ff23f6c | Shot-Erkennung nur FFmpeg-Szenen |
| R-11 | R-10 | API/Adapter | Pin/Lizenz/Validator + Capsule-Validator | dab8559 | Capsule-Generierung und Release-Bundling fehlen |
| R-12 | R-10 | REA-UI/API | videomd-Export + Validierung | dab8559 | native Ansicht bleibt separates Markdown |
| R-13 | — | UI/Galerie | 21 Previews visuell | 79a31be | keine Keyframes |
| R-14 | — | UI/Galerie | 6 Previews + Kontaktbogen | 79a31be | FFmpeg-Templates, kein Remotion |
| R-15 | — | Productions | 3 Frames, ffprobe | 79a31be | prozedural, keine KI-Generierung |
| R-16 | — | Productions | 4 Frames, ffprobe | 79a31be | 1080×1920, nicht 4K |
| R-17 | R-10, R-11 | — | nicht getestet | — | kein Generator |
| R-18 | — | — | nicht getestet | — | nur FFmpeg |
| R-19 | R-17 | — | nicht getestet | — | — |
| R-20 | R-07 | Gym | 12 Tasks, 12/12 verified | f735796 | regelbasiert, keine LLM-Agenten |
| R-21 | R-20 | Dataset | 28 validiert / 12 abgelehnt | f735796 | keine Teacher-Provider-Ausgaben |
| R-22 | R-21 | Gym/Champion | Champion v1 + Rollback | f735796 | Produktion übernimmt Champion nicht |
| R-23 | R-21 | — | nicht getestet | — | keine Modellgewichte trainiert |
| R-24 | R-07 | UI-Test | Browser-Klicks | a797527 | keine nativen OS-Eingaben |
| R-25 | — | UI | Screenshots | a301292 | Responsive-Breakpoints, kein Dock-Layout |
| R-26 | R-06, R-28 | dist | Portable-Smoke + SHA256 | e2438bb | unsigniert, kein MSI, Setup nicht interaktiv |
| R-27 | R-02 | DPAPI | Scan + Diff-Review | aaf19c1 | DPAPI nutzergebunden |
| R-28 | — | pytest | 165 passed + Ruff | cea5858 | Capture-Suite opt-in, zweimal ohne Abschluss |
| R-29 | — | docs | Review | 71f1b7f | laufend gepflegt |
| R-30 | — | — | keine | — | keine verifizierte API |
