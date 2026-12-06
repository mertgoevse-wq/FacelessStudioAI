# Requirements Matrix

Statuswerte: NOT STARTED · IN PROGRESS · IMPLEMENTED · INTEGRATED · VERIFIED ·
PARTIAL · MOCK ONLY · BLOCKED · FAILED.

`IMPLEMENTED` bedeutet Code vorhanden, nicht geprüft. `VERIFIED` bedeutet:
tatsächlich ausgeführt und mit Pfad/Log belegt. Maßgeblicher Teststand:
**290 passed, 7 network-deselected** (`pytest tests -q`, 05.12.2026);
früherer Stand 193 Tests mit Upstream-Inhalten; Clean-Archiv 188 passed/5 skipped.

| Cinema Director | Status | Nachweis |
|---|---|---|
| Gate A · Studio-Arbeitsbereiche | PARTIAL | Drei Modi an derselben Sequenz, Medien- und Renderpfad mit Playwright geprüft. Weitere Editor- und Produktionsfunktionen offen. [Visual QA](VISUAL_QA.md) |
| Gate B · ChatGPT | PARTIAL | Offizieller lokaler Flow implementiert. OAuth- und Tokenvertrag mit Fixtures getestet. Echte Kontofreigabe und Inferenz offen. [Kontoseite](cinema-director-chatgpt.png) |
| Gate C · Codex App Server | PARTIAL | Reale stdio-Verbindung, Lesesitzung und Start-Event verifiziert. Authentifizierte Turns und Modell-Tool-Aufrufe offen. [Provider Hub](cinema-director-codex-session.png) |
| Studio Control Protocol | PARTIAL | Drei lokale typisierte Lesewerkzeuge. Ereignisstream und Cursor-Wiederaufnahme echt ausgeführt. [Protokoll](STUDIO_CONTROL.md) |
| Gate D · Beobachtbare Agenten | PARTIAL | Drei echte aufeinanderfolgende Rollen mit einem Kilo-Free-Provider am selben Projekt. Parallele Agententasks, mehrere Provider und Cursor offen. [Nachweis](aura-one-evidence.json) |
| Produktion A · AURA | PASS | Eigenständige 16-s-Schnittfassung mit 4 animierten Einstellungen, Stereo-Score und überprüftem Export. [Nachweis](AURA_ONE.md) |
| OmniRoute | PARTIAL | 16.971 reale Katalogeinträge im Provider Hub, Inferenz erst nach abgesicherter Free-Weiterleitung. [Nachweis](omniroute-live-2026-12-05.json) |
| NVIDIA Nemotron | PARTIAL | Authentifizierter Katalog, HTTP 403 bei Ultra, Lightning und Bolt. [Nachweis](nvidia-nemotron-live-2026-12-05.json) |
| Timeline Undo/Redo | PASS | Persistiert und mit Neustart, konkurrierender Revision, fehlenden Medien und Browser-Interaktion geprüft. [Visual QA](VISUAL_QA.md) |

| ID | Prio | Anforderung | Status | Nachweis / Einschränkung |
|---|---|---|---|---|
| R-01 | P0 | Repository konsolidieren, Dead Code prüfen | PARTIAL | Launcher-Duplikate entfernt; `.gitmodules` für beide Upstreams vorhanden; Ruff grün; weitere Altlasten nicht massenhaft gelöscht |
| R-02 | P0 | 9 cc-Provider sicher migrieren | VERIFIED | 9/9 DPAPI-Import, Report ohne Secrets |
| R-03 | P0 | Provider-Verbindungen real testen | PARTIAL | 4/9 Chat OK; **Kilo Free anonym live: 16 Free-Modelle, PONG, SSE, JSON, 8-Modell-Fähigkeitsstichprobe**; NVIDIA 403, weitere 402/403/429 |
| R-04 | P0 | Rate-Limiter/Queue/Circuit Breaker | VERIFIED | `providers/orchestrator.py` + `RateGate`; NVIDIA lokal 40 RPM, Kilo Free 200/h; Streaming nutzt dasselbe Gate und das 0-EUR-Budget-Gate; Unit-Tests; NVIDIA-Live weiter 403 |
| R-05 | P1 | Lokale Modelle erkennen/benchmarken | BLOCKED | Ollama ohne Modelle, LM Studio nur TTS |
| R-06 | P0 | Desktop-App tatsächlich starten | VERIFIED | Portable-EXE aus frischem Checkout mit frischem Datenordner und `FACELESS_HEADLESS`; Edge-App-Fenster nicht erneut visuell geprüft |
| R-07 | P0 | Projekte/Timeline persistent bearbeiten | VERIFIED | SQLite + HTTP + UI-Klicks, Revisionen, Drag/Trim/Split, echter Asset-Bezug |
| R-08 | P0 | Timeline real rendern | VERIFIED | 3,6-s-MP4 aus echten Medien, Dissolve/Gain/AAC, 72.112 B, im Monitor abgespielt |
| R-09 | P0 | Sichtbare Agentenarbeit | PARTIAL | Live-Cinema zeigt echte parallele Crew-Zustände, einzelne Ergebnisse und Timeline-Änderungen; Desktop-Steuerung durch Agenten offen |
| R-10 | P0 | REA-Analyse | INTEGRATED | Medienimport und gepinnter Offline-Upstream im Studio mit Shot-Timeline, Keyframes, Bericht und Vergleichsplayer |
| R-11 | P1 | Upstream [rea-video](https://github.com/JuneYaooo/rea-video)/[capsule-cinema](https://github.com/JuneYaooo/capsule-cinema) | PARTIAL | Upstream-Analyse im Quellruntime; `art_motion` und lokale Capsule validiert; Capsule-Produktion und Windows-Paket offen |
| R-12 | P1 | VIDEO.md Import/Export | VERIFIED | Upstream-ZIP nach Download und Entpacken mit `videomd==1.2.0` validiert; älterer nativer Export ebenfalls geprüft |
| R-13 | P0 | Effects Studio mit echten Previews | PARTIAL | 21 Vorschauen + Galerie; kein Parameter-Inspector |
| R-14 | P0 | Template-Marketplace | VERIFIED | 6 Vorschauen + Kontaktbogen + Galerie |
| R-15 | P0 | Premium-Commercial | VERIFIED | 16,708 s, 3 Frames geprüft |
| R-16 | P0 | What-if-Doku ~120 s | VERIFIED | 120,208 s, 6 Shots, 4 Frames geprüft |
| R-17 | P1 | REA-Rekonstruktion als neuer Film | PARTIAL | Schnittprofil übernehmbar, Shotplan als editierbares Storyboard renderbar und in REA vergleichbar; generierte Filmszenen und Audio aus dem Brief offen |
| R-18 | P1 | Remotion/Blender-Explainer | NOT STARTED | nur FFmpeg-Templates |
| R-19 | P2 | Character Continuity | NOT STARTED | — |
| R-20 | P1 | Studio Gym Tasks | VERIFIED | 12/12 verified, 10/12 direct |
| R-21 | P1 | Demonstrationen + Dataset | VERIFIED | 28 validiert, 12 abgelehnt, 16/3/9 Splits |
| R-22 | P1 | Champion-Challenger + Rollback | VERIFIED | Champion v1 wird von `ProviderRuntime` geladen und in echten Groq-Requests verwendet; Rollback-Test vorhanden |
| R-23 | P2 | Fine-Tuning | NOT STARTED | Hardware/Lizenz; nicht behauptet |
| R-24 | P1 | Computer Use / UI-Automation | PARTIAL | Browser-Klicks auf echter App; keine OS-Eingaben |
| R-25 | P1 | Professionelles Design | PARTIAL | NLE-Workspace mit Media Bin/Monitor/Timeline/Inspector/Receipt; 1600×900 + drei Viewports mit Drag/Trim/Split/Reload; Storage-Settings-UI; vollständige Interaktionsregression offen |
| R-26 | P0 | Windows-Release | VERIFIED | Clean-Archive-Build aus frischem venv + Portable/ZIP/Setup, SHA256 OK; 16/16 Installer-Checks und Silent-Zyklus; kein separates OS-Konto/interaktive Dialoge |
| R-27 | P0 | Secret-Sicherheit | VERIFIED | DPAPI, keine Keys in Reports; Scan vor Commit |
| R-28 | P0 | Vollständige Test-Baseline | VERIFIED | **271 passed, 7 network-deselected**; Clean-Archiv 188 passed/5 skipped; Capture-Suite opt-in, weiterhin ohne Abschluss |
| R-29 | P0 | Mission-Control-Dokumente | IMPLEMENTED | dieser Ordner inkl. RELEASE_STATUS |
| R-30 | P2 | Google AI Pro / Flow | NOT STARTED | keine verifizierte API |
| R-31 | P0 | Storage-Management + Preflight | VERIFIED | `storage/manager.py`, API/UI, 26 Tests; 507 vor Render/Upload, 411 ohne Content-Length, 409 bei Überschreitung der deklarierten Länge; Cleanup nur im app-eigenen Cache-Unterbaum oder markierte leere externe Caches; Pfadwechsel bis Neustart gesperrt |
| R-32 | P1 | Reproduzierbarer UI-QA-Harness | VERIFIED | `scripts/qa/studio_ui_check.py` + `make_fixtures.py` + README + 5 Contract-Tests; leerer Datenordner, 3 Viewports + Drop, Exit 0 |
| R-33 | P0 | Strikte 0-EUR-Policy ohne Unknown-Price-Bypass | VERIFIED | `providers/policy.py`; free/local erlaubt, bekannte Preise immer blockiert, unbekannte Preise nur per Provider-Opt-in, automatische Fallbacks nur free/local; Chat/Stream/JSON/Probe via `ProviderRuntime`; Regressionen |
| R-34 | P1 | Modellfähigkeiten statt Discovery-Annahme | PARTIAL | persistierte Text-/JSON-Probe mit Evidenz; live 8/16 getestet: 6× Text OK, 5× Text+JSON OK, 1× Toolcall-only unsupported, 1× Text/429 und 1× JSON/Length unverified; UI-Badges 1280×720 |

## Bewusst nicht als erledigt markiert

- „Autonome Multi-Agent-Produktion“ im Sinne sichtbarer paralleler Cursor.
- KI-Videogenerierung, 4K, Charakterkonsistenz, Musik.
- Vollständige generative Capsule-Produktion (Adapter/Validierung vorhanden).
- Fine-Tuning von Modellgewichten.

## Detailnachweise je Anforderung

| ID | Abhängigkeiten | Integration | Teststatus | Commit | Verbleibende Einschränkung |
|---|---|---|---|---|---|
| R-01 | — | Repository | Ruff, Import-Smoke | 969342b | keine Massenlöschung; beide Upstreams als Git-Submodule mit `.gitmodules` |
| R-02 | — | Provider Hub / DPAPI | Import-Report 9/9 | aaf19c1 | Keys nicht im Release-Build |
| R-03 | R-02 | Provider Hub | Live-Probes 4/9 OK + Kilo-Free-Live | HEAD | Kilo Free anonym PONG/SSE/JSON; NVIDIA 403, weitere 402/429 |
| R-04 | R-02 | Runtime | Unit-Tests + echte Requests | f73ec60 | Runtime nutzt 40 RPM bzw. 200/h aus dem Katalog; Anbieter-Limit nicht live messbar (NVIDIA 403) |
| R-05 | — | — | keine | — | Ollama ohne Modelle, LM Studio nur TTS |
| R-06 | R-26 | Desktop-Launcher | Portable-Smoke aus Clean-Build | final | natives Edge-Fenster nicht gescreenshottet |
| R-07 | — | API/UI/Runtime | Studio-/Medien-Suite + Browser | final | kein Undo/Redo |
| R-08 | R-07 | API/Renderer | Render 3,6 s, Dissolve/Gain/AAC, Poster | final | kein 4K, nur Dissolve als visueller Übergang |
| R-09 | R-07 | Studio-UI/Events | Event-Feed geprüft | 6e77b3d | keine OS-Cursor, keine UI-Automation |
| R-10 | — | API/UI | 6 REA-Tests + 2 Filme | ff23f6c | Shot-Erkennung nur FFmpeg-Szenen |
| R-11 | R-10 | API/Adapter | Pin/Lizenz/Validator, Shim, lokale Capsule 0/0 | final | kein Provider-Lauf; Release-Bundling fehlt bewusst |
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
| R-22 | R-21 | Gym/Champion/Runtime | Champion v1 + Rollback + echte Groq-Requests | 969342b | Produktion übernimmt Champion v1; kein Modelltraining |
| R-23 | R-21 | — | nicht getestet | — | keine Modellgewichte trainiert |
| R-24 | R-07 | UI-Test | Browser-Klicks | a797527 | keine nativen OS-Eingaben |
| R-25 | — | UI | Screenshot 1600×900 + Playwright, 3 Viewports | final | Dissolve/Undo/Recovery offen |
| R-26 | R-06, R-28 | dist | Clean-Build + Smoke + 16/16 Installer + Silent-Zyklus | final | unsigniert; kein separates OS-Konto/interaktive Dialoge |
| R-27 | R-02 | DPAPI | Scan + Diff-Review | aaf19c1 | DPAPI nutzergebunden |
| R-28 | — | pytest | 271 passed, 7 network-deselected; 188+5 im Clean-Archiv; Ruff | final | Capture-Suite opt-in, weiterhin ohne Abschluss |
| R-29 | — | docs | Review | 71f1b7f | laufend gepflegt |
| R-30 | — | — | keine | — | keine verifizierte API |
| R-31 | R-07 | Storage/API/UI | 26 Tests + Live-Server + 1280×720-Screenshot | HEAD | externe Laufwerke/Remount und tatsächlicher SSD-Wechsel offen |
| R-32 | R-07 | QA | 5 Contract-Tests + Clean-Checkout-Lauf mit FFmpeg-Fixtures, Exit 0 | HEAD | Server/FFmpeg/Chromium erforderlich |
