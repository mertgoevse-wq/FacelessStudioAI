# Product Reality Matrix — Faceless Studio AI

Stand: 04.12.2026. Diese Datei ersetzt den früheren 92-Test-/„UI-Mock“-Stand.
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
| Portable Windows-Release | **RELEASE_VERIFIED** | frisches `git archive`, neue venv, 172+5 Tests, SHA256 3× OK, Smoke | unsigniert; Setup nicht interaktiv getestet |
| Provider-Orchestrator + Champion | **LIVE_PROVIDER_VERIFIED** | Champion v1/`verified` in echten Groq-Requests; Nara→Groq-Fallback; Runtime-Evidenz | keine Kostenabrechnung; 402/429-Rotation fehlt |
| Provider Hub / DPAPI | **INTEGRATION_VERIFIED** | 9/9 Credential-Import, Tests, Secret-freie Reports | 3/9 Provider antworteten live; Rest 402/403/429 |
| SQLite-Projektzustand | **INTEGRATION_VERIFIED** | Projekt-/Clip-/Render-API + Persistenz-Tests | Undo/Redo, Drag&Drop, volle OCC-UI fehlen |
| Multitrack-Timeline | **PARTIAL** | API + Timeline-Tests + 12-Frame-Dissolve | Render ist stummer Karten-/Struktur-Render; keine echten Medien, Gain ohne Audio |
| Effekte | **PARTIAL** | 21 Effekt-Previews + Galerie | kein vollständiger Parameter-Inspector/Effect-Stack |
| Templates | **INTEGRATION_VERIFIED** | 6 Vorlagen + Kontaktbogen, Regeneration im Clean-Build | FFmpeg-Karten, kein Remotion/3D |
| REA-Analyse | **INTEGRATION_VERIFIED** | echte FFmpeg-Messungen, API/UI, VIDEO.md-Export | keine semantische Szenen-/Objekt-/Gesichtsanalyse |
| rea-video / capsule-cinema Upstream | **PARTIAL** | gepinnte Submodule, Apache-2.0, Adapter, echte Validatoren | Capsule-Validator scheitert auf Windows; keine Generierung |
| VIDEO.md | **INTEGRATION_VERIFIED** | `videomd==1.2.0` validiert native Exporte (6 Shots, 0 Fehler) | Import/Versionierung nur v1 |
| Multi-Agent-Runtime | **PARTIAL** | Agenten-/Scheduler-/Runtime-Tests, Event-Feed | kein vollständiger autonomer Produktionslauf mit neun Agenten |
| Computer Use | **PARTIAL** | Browser-Klicks auf echter App | keine OS-level Eingaben, kein Human Takeover |
| Web-Studio | **IMPLEMENTED** | SPA/API vorhanden, UI-Aktionen getestet | visuelle Prüfung und professioneller Editing-Workspace nicht abgeschlossen |
| Produktions-Wiedergabe | **PARTIAL** | API/UI meldet `available` und deaktiviert fehlende Medien; lokale Demo-MP4s werden nur per Opt-in gestaged | Clean-Paket enthält 0 abspielbare Demo-Produktionen |
| KI-Videogenerierung | **NOT_STARTED** | — | keine verifizierte Text-/Image-to-Video-API im Build |
| 4K / Character Continuity / Musik | **NOT_STARTED** | — | nicht behauptet |
| Gym / Champion-Konfiguration | **UNIT_VERIFIED** | 12/12 Gym-Tasks, Champion-Audit | regelbasiert, kein Fine-Tuning; kein cinematografischer Qualitätsbeweis |
| Capture-Suite | **PARTIAL** | opt-in Playwright-Tests | zwei Läufe ohne Abschluss; nicht als bestanden gezählt |

## Nicht behauptet

- „KI-generierte Filme“: Die vorhandenen Commercial-/What-if-Filme sind
  prozedurale FFmpeg-Motion-Graphics.
- „4K“: Die Produktionen liegen in 1080×1920 vor.
- „Computer Use“: Der Event-Feed ist keine OS-Automation.
- „Integriert“ für Capsule-Generierung: Der Upstream-Validator liefert auf
  Windows einen reproduzierbaren Pfadfehler.
- „Byte-identisch reproduzierbar“: Der Build ist reproduzierbar ausführbar,
  nicht byte-identisch.

## Nächste Reality-Checks

1. Setup/Uninstaller in einem isolierten Benutzerprofil interaktiv prüfen.
2. Einen vollständigen Produktionslauf mit echten Medien und Audio rendern;
   erst danach Timeline/Transition als „echt“ bezeichnen.
3. Capsule-Windows-Bug upstream beheben oder dokumentiert umgehen und eine
   autorisierte Generierung ausführen.
4. Frontend bei 1280×720, 1366×768 und 1920×1080 visuell prüfen.
5. Capture-Suite abschließen oder dauerhaft als nicht bestanden führen.
