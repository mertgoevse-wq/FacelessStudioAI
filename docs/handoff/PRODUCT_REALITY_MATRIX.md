# Product Reality Matrix — Faceless Studio AI

Stand: 05.12.2026 (2.8.0). Diese Datei ersetzt den früheren 92-Test-/„UI-Mock“-Stand.
Sie unterscheidet Code, Tests, erreichbare API, bedienbare UI und echte
Runtime-Ausführung. Die autoritativen Testzahlen stehen in
`docs/mission/TEST_EVIDENCE.md`, die Anforderungen in
`docs/mission/REQUIREMENTS_MATRIX.md`.

Statuswerte: NOT_STARTED · SCAFFOLDED · IMPLEMENTED · UNIT_VERIFIED ·
INTEGRATION_VERIFIED · RUNTIME_VERIFIED · LIVE_PROVIDER_VERIFIED ·
VISUALLY_VERIFIED · RELEASE_VERIFIED · PARTIAL · BLOCKED.

| Feature / Modul | Tatsächlicher Status | Evidenz | Offene Lücke |
|---|---|---|---|
| Kanonischer Desktop-Einstieg | **RUNTIME_VERIFIED** | `desktop_launcher.py`; `Start-Studio.ps1` nur Wrapper; Duplikate entfernt | natives Edge-Fenster nicht erneut gescreenshottet |
| Portable Windows-Release | **RELEASE_VERIFIED** | frisches `git archive`, neue venv, 188+5 Tests, SHA256 3× OK, Smoke | unsigniert; Setup nicht interaktiv/separatem OS-Konto getestet |
| Provider-Orchestrator + Champion | **LIVE_PROVIDER_VERIFIED** | Champion v1/`verified` in echten Groq-Requests; Nara→Groq-Fallback; Runtime-Evidenz | keine Kostenabrechnung; 402/429-Rotation fehlt |
| Provider Hub / DPAPI | **INTEGRATION_VERIFIED** | 9/9 Credential-Import, Tests, Secret-freie Reports; Kilo Free anonym live (16 Free-Modelle, PONG, SSE, JSON) | NVIDIA live weiter 403; 402/403/429 bei mehreren Anbietern |
| Storage Management | **RUNTIME_VERIFIED** | `scripts/storage/manager.py`; echte Laufwerkswerte, 10 Kategorien, Preflight/507, 411 ohne Content-Length, 409 bis Neustart nach Pfadwechsel und bei Überschreitung der angekündigten Länge, Cleanup nur im app-eigenen Cache-Unterbaum/markierte externe Caches, API + Settings-UI; 26 Tests | externe SSD/alternative Laufwerke und Neustart-Remount nur mit gemockter Laufwerksmessung geprüft |
| Reproduzierbarer QA-Harness | **RUNTIME_VERIFIED** | `scripts/qa/studio_ui_check.py` + `make_fixtures.py`, README, 5 Contract-Tests; leerer Datenordner, 3 Viewports + Drop mit Exit 0 | benötigt laufenden Server, FFmpeg und Chromium; kein nativer Explorer-Drag |
| SQLite-Projektzustand | **INTEGRATION_VERIFIED** | Projekt-/Clip-/Render-API + Persistenz-Tests; Media-Drop im Web-Studio verifiziert | Undo/Redo und volle OCC-UI fehlen |
| Multitrack-Timeline | **RUNTIME_VERIFIED** | echte importierte Assets, ffprobe, 12-Frame-Dissolve, −6 dB Gain, AAC, Render 72.112 B / 3,6 s, RGB 126/0/128 | Keyframes, Farbkorrektur, Undo/Redo fehlen; Trim-Wellenform jetzt quellfensterkorrekt |
| Effekte | **PARTIAL** | 21 Effekt-Previews + Galerie | kein vollständiger Parameter-Inspector/Effect-Stack |
| Templates | **INTEGRATION_VERIFIED** | 6 Vorlagen + Kontaktbogen, Regeneration im Clean-Build | FFmpeg-Karten, kein Remotion/3D |
| REA-Analyse | **INTEGRATION_VERIFIED** | echte FFmpeg-Messungen, API/UI, VIDEO.md-Export | keine semantische Szenen-/Objekt-/Gesichtsanalyse |
| rea-video / capsule-cinema Upstream | **PARTIAL** | gepinnte Submodule, Apache-2.0, Adapter, echte Validatoren, Windows-Pfad-Shim, lokale Capsule 0/0 | keine Provider-Generierung; 1 Upstream-Capsule fehlerhaft |
| VIDEO.md | **INTEGRATION_VERIFIED** | `videomd==1.2.0` validiert native Exporte (6 Shots, 0 Fehler) | Import/Versionierung nur v1 |
| Multi-Agent-Runtime | **PARTIAL** | Agenten-/Scheduler-/Runtime-Tests, Event-Feed | kein vollständiger autonomer Produktionslauf mit neun Agenten |
| Computer Use | **PARTIAL** | Browser-Klicks auf echter App | keine OS-level Eingaben, kein Human Takeover |
| Web-Studio | **VISUALLY_VERIFIED** | NLE-Workspace, Media Bin, Monitor, Timeline mit echter Wellenform, Inspector, Receipt; Screenshot + Playwright bei 1600×900; zusätzlich 1280×720/1366×768/1920×1080 mit Clip-Drag/Trim/Split/Reload und synthetischem Media-Drop, 0 Konsolenfehler; jetzt reproduzierbar über den versionierten Harness | Dissolve, Recovery und vollständige Interaktionsregression offen; echter OS-Dateimanager-Drag ungetestet; `app.js`/CSS noch groß |
| Produktions-Wiedergabe | **PARTIAL** | API/UI meldet `available`; Quell-Preview 2/2, Clean-Paket korrekt 0/2 (`media_not_packaged`) | Clean-Paket enthält 0 abspielbare Demo-Produktionen; Timeline davon unabhängig |
| KI-Videogenerierung | **NOT_STARTED** | — | keine verifizierte Text-/Image-to-Video-API im Build |
| 4K / Character Continuity / Musik | **NOT_STARTED** | — | nicht behauptet |
| Gym / Champion-Konfiguration | **UNIT_VERIFIED** | 12/12 Gym-Tasks, Champion-Audit | regelbasiert, kein Fine-Tuning; kein cinematografischer Qualitätsbeweis |
| Capture-Suite | **PARTIAL** | opt-in Playwright-Tests | zwei Läufe ohne Abschluss; nicht als bestanden gezählt |

## Nicht behauptet

- „KI-generierte Filme“: Die vorhandenen Commercial-/What-if-Filme sind
  prozedurale FFmpeg-Motion-Graphics.
- „4K“: Die Produktionen liegen in 1080×1920 vor.
- „Computer Use“: Der Event-Feed ist keine OS-Automation.
- „Capsule-Provider-Generierung“: Nur die lokale Paketgenerierung ist
  belegt. Der Upstream-Pfadfehler wird durch einen Studio-Shim umgangen.
- „Byte-identisch reproduzierbar“: Der Build ist reproduzierbar ausführbar,
  nicht byte-identisch.

## Nächste Reality-Checks

1. Setup/Uninstaller in einem **separaten Windows-Benutzerkonto** und
   interaktiv mit echten Dialogen prüfen.
   Storage-Pfade auf einer externen SSD/alternativem Laufwerk inklusive
   Neustart-Remount prüfen.
2. Capsule-Provider-Generierung autorisieren und ausführen; bis dahin
   bleibt nur die lokale Paketgenerierung belegt.
3. Dissolve und Recovery bei 1280×720, 1366×768 und 1920×1080 prüfen;
   Layout, Clip-Drag, Trim, Split, Reload und synthetischer Media-Drop sind
   verifiziert und über `scripts/qa/studio_ui_check.py` reproduzierbar.
4. Timeline v2: Keyframes, Undo/Redo, Audio-Ducking, Farbkorrektur.
5. Capture-Suite abschließen oder dauerhaft als nicht bestanden führen.
