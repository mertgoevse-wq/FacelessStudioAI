# Next Checkpoint

Stand: 04.12.2026, Commit nach dem Launcher-/Upstream-Block.

## Verifizierter Zustand

- Kanonischer Einstieg: `desktop_launcher.py`; `Start-Studio.ps1` ist ein
  dünner Wrapper. `Start-Studio.bat` und `scripts/desktop_shell.py` wurden
  entfernt.
- 176 Tests und Ruff grün; Capture-Suite weiterhin nicht abgeschlossen.
- Portable-Smoke und Clean-Archive-Build: siehe `CLEAN_BUILD_REPORT.md` und
  `TEST_EVIDENCE.md`.
- Champion v1 (`verified`, max. 2 Versuche) wird von `ProviderRuntime`
  geladen; echte Groq-Requests und ein echter Nara→Groq-Fallback sind belegt.
- `rea-video`/`capsule-cinema` sind gepinnte Submodule; VIDEO.md v1 wird mit
  `videomd` validiert. Details: `UPSTREAM_INTEGRATION_REPORT.md`.

## Nächste Schritte (priorisiert)

1. **Capsule-Generierung wirklich ausführen**: mit einem autorisierten,
   kostenlosen Testprojekt und den vorhandenen Providern; Ergebnis und
   Kosten in `artifacts/evidence/` ablegen. Bis dahin bleibt R-11 PARTIAL.
2. **Setup/Uninstaller kontrolliert testen**: in einem isolierten
   Benutzerprofil oder mit expliziter Freigabe, ohne die produktive
   Installation zu überschreiben. Danach R-26 auf RELEASE_VERIFIED heben.
3. **REA semantisch erweitern**: optionale VLM-/Speech-Adapter, getrennt von
   den gemessenen Feldern; keine erfundenen Kamera-/Objektangaben.
4. **Timeline/Effects-Ausbau**: echte Video-/Audio-Multitracks, Overblend-
   Render, Gain, Keyframes und Inspector. Der aktuelle Render ist weiterhin
   ein stummer Struktur-Render aus Karten.
5. **Frontend-Audit**: Workspace-Modi und visuelle Prüfung bei 1280×720,
   1366×768 und 1920×1080; keine Behauptung „professionell“ ohne Screenshots.
6. **Computer Use**: nur echte Browser-/OS-Aktionen mit Ownership,
   Emergency Stop und Human Takeover; Event-Feed ist keine Automation.

## Arbeitsbaum

`dist/` ist absichtlich nicht getrackt; die Release-Artefakte werden aus dem
jeweiligen Commit gebaut. Die Submodule sind lokal initialisiert; ein
frischer Checkout braucht `git submodule update --init rea-video capsule-cinema`.
