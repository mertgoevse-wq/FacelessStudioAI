# Offene Aufgaben

## In dieser Session abgeschlossen

1. Windows-Build aus frischem `git archive`, neuer CPython-3.14.7-venv und
   ausschließlich manifestierten Dependencies gebaut.
2. Portable/ZIP/Setup mit SHA256 3× OK; SBOM und Drittlizenzen eingebettet.
3. Portable-Smoke mit frischem Datenordner: Health, 21 Effekte, 6 Templates,
   Champion v1, Projekt + 2 Clips + Dissolve, echter Render, Port zu.
4. 177 Tests mit Upstream-Inhalten auf den Pins grün; im Archiv ohne diese Inhalte 172 passed,
   5 ehrliche Skips; Ruff grün.
5. Reproduzierbarkeitsfehler behoben: Python-3.14-taugliche Requirements,
   OpenTelemetry-Pin, AV/ctranslate2-Pin für Transcribe-Tests.
6. Launcher-Duplikate entfernt; `.gitmodules` und gepinnte Upstream-Adapter
   vorhanden.
7. Champion/Provider-Orchestrator mit echten Requests belegt.
8. Audit-Runden mit Behebung der bestätigten Befunde.

## Nach dieser Session (priorisiert)

1. **Capsule-Generierung**: Upstream-Windows-Pfadfehler beheben/umgehen und
   eine autorisierte Generierung ausführen. Bis dahin PARTIAL.
2. **Setup/Uninstaller**: kontrollierten Installationszyklus in isoliertem
   Profil durchführen; produktive Installation nicht überschreiben.
3. **Echte Timeline**: Video-/Audio-Multitracks, echter Dissolve über zwei
   Clips, Gain, Keyframes, Undo/Redo, Drag&Drop und Inspector.
4. **Visueller Frontend-Audit**: 1280×720, 1366×768, 1920×1080; Screenshots
   und konkrete UX-Fixes statt Behauptungen.
5. **Provider-Härtung**: 402/403/429 unterscheiden, Rotation, Kostenmessung,
   keine unkontrollierten Retries.
6. **Computer Use**: echte Browser-/OS-Aktionen mit Ownership, Pause,
   Emergency Stop und Human Takeover.
7. **Echte generative Assets**: nur mit verifizierter, autorisierter API;
   sonst transparent als nicht verfügbar ausweisen.
8. **4K/Character Continuity/Musik**: erst nach echtem Renderpfad und
   lizenzgeprüften Assets behaupten.
9. **Capture-Suite**: abschließen oder dauerhaft als nicht bestanden führen.
10. **Release-Härtung**: Code-Signierung, MSI/Inno-Entscheidung,
    FFmpeg-Bündelung nur mit GPL-Compliance.

## Bewusst nicht geplant

- Automatische Selbstmodifikation des Produktionscodes.
- Automatische Deployments oder Push.
- Kostenpflichtige Fallbacks ohne Freigabe.
