# Requirements Matrix

Statuswerte: NOT STARTED · IN PROGRESS · IMPLEMENTED · INTEGRATED · VERIFIED ·
PARTIAL · MOCK ONLY · BLOCKED · FAILED.

`IMPLEMENTED` bedeutet Code vorhanden, nicht geprüft. `VERIFIED` bedeutet:
tatsächlich ausgeführt und mit Pfad/Log belegt.

| ID | Prio | Anforderung | Status | Nachweis / Einschränkung |
|---|---|---|---|---|
| R-01 | P0 | Repository konsolidieren, Dead Code prüfen | PARTIAL | Inventar + Ruff-Lauf; keine Massenlöschung |
| R-02 | P0 | 9 cc-Provider sicher migrieren | VERIFIED | 9/9 DPAPI-Import, Report ohne Secrets |
| R-03 | P0 | Provider-Verbindungen real testen | PARTIAL | 3/9 Chat OK; NVIDIA 403, 3×402, 403 Consent, 429 |
| R-04 | P0 | Rate-Limiter/Queue/Circuit Breaker | IMPLEMENTED | `providers/orchestrator.py`, Tests; 840 RPM unverifiziert |
| R-05 | P1 | Lokale Modelle erkennen/benchmarken | BLOCKED | Ollama ohne Modelle, LM Studio nur TTS |
| R-06 | P0 | Desktop-App tatsächlich starten | VERIFIED | Server + Browser-Fenster, Screenshots |
| R-07 | P0 | Projekte/Timeline persistent bearbeiten | VERIFIED | SQLite + HTTP + UI-Klicks, Revisionen |
| R-08 | P0 | Timeline real rendern | VERIFIED | 8,0-s-MP4 aus 2 Clips, in Vorschau abgespielt |
| R-09 | P0 | Sichtbare Agentenarbeit | PARTIAL | echte Server-Events; keine OS-Cursor/Automation |
| R-10 | P0 | REA-Analyse | IMPLEMENTED | echte FFmpeg-Messungen an 2 Filmen |
| R-11 | P1 | Upstream rea-video/capsule-cinema | NOT STARTED | keine Lizenz-/API-Prüfung, kein Adapter |
| R-12 | P1 | VIDEO.md Import/Export | PARTIAL | eigenes Schema, kein Upstream-Validator |
| R-13 | P0 | Effects Studio mit echten Previews | VERIFIED | 21 Vorschauen + Galerie, visuell geprüft |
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
| R-26 | P0 | Windows-Release | IN PROGRESS | Portable/Setup/ZIP werden gebaut |
| R-27 | P0 | Secret-Sicherheit | VERIFIED | DPAPI, keine Keys in Reports; Scan vor Commit |
| R-28 | P0 | Vollständige Test-Baseline | IN PROGRESS | Teilsuiten grün; Gesamtlauf am Ende |
| R-29 | P0 | Mission-Control-Dokumente | IN PROGRESS | dieser Ordner |
| R-30 | P2 | Google AI Pro / Flow | NOT STARTED | keine verifizierte API |

## Bewusst nicht als erledigt markiert

- „Autonome Multi-Agent-Produktion“ im Sinne sichtbarer paralleler Cursor.
- KI-Videogenerierung, 4K, Charakterkonsistenz, Musik.
- Upstream-REA/Capsule-Integration.
- Fine-Tuning von Modellgewichten.
