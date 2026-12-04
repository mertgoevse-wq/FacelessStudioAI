# Next Checkpoint

Stand: 04.12.2026, finaler Release-Checkpoint `c2cc9ef`.

## Verifizierter Zustand

- Kanonischer Einstieg: `desktop_launcher.py`; `Start-Studio.ps1` ist ein
  dünner Wrapper. `Start-Studio.bat` und `scripts/desktop_shell.py` wurden
  entfernt; es gibt keinen zweiten Server-Startpfad.
- **177 Tests** mit Upstream-Inhalten auf den Pins grün; im frischen Archiv ohne
  Submodule **172 passed, 5 skipped**; Ruff grün.
- Clean-Build aus neuer CPython-3.14.7-Build-venv und `git archive`
  erfolgreich; Portable/ZIP/Setup mit SHA256 3× OK, 21/21 Effekten und
  6/6 Templates; SBOM 34 Laufzeitpakete, 66 Lizenzdateien.
- Portable-Smoke: Health, Champion v1 (`verified`), 2 Produktions-Manifeste
  mit 0 gepackten Medien (keine toten URLs), Projekt + 2 Clips + Dissolve
  (12 F), Render `done` (18.583 Bytes), Port geschlossen.
- Champion v1 wird von `ProviderRuntime` geladen; echte Groq-Requests und ein
  echter Nara→Groq-Fallback sind belegt.
- `rea-video`/`capsule-cinema` sind gepinnte Submodule; VIDEO.md v1 wird mit
  `videomd` validiert. Capsule-Validator bleibt auf Windows PARTIAL.

## Nächste Schritte (priorisiert)

1. **Capsule-Generierung wirklich ausführen**: Upstream-Pfadfehler
   (`recipe not listed in read_order`) beheben oder dokumentiert umgehen; mit
   autorisiertem, kostenlosem Testprojekt und vorhandenen Providern. Bis
   dahin bleibt R-11 PARTIAL.
2. **Setup/Uninstaller kontrolliert testen**: in einem isolierten
   Benutzerprofil oder mit expliziter Freigabe, ohne die produktive
   Installation zu überschreiben. Danach die Setup-Lücke schließen.
3. **Timeline/Effects-Ausbau**: echte Video-/Audio-Multitracks, echter
   Dissolve über zwei Clips, Gain, Keyframes und Inspector. Der aktuelle
   Render ist weiterhin ein stummer Struktur-Render aus Karten.
4. **REA semantisch erweitern**: optionale VLM-/Speech-Adapter, getrennt von
   den gemessenen Feldern; keine erfundenen Kamera-/Objektangaben.
5. **Frontend-Audit**: Workspace-Modi und visuelle Prüfung bei 1280×720,
   1366×768 und 1920×1080; keine Behauptung „professionell“ ohne Screenshots.
6. **Computer Use**: nur echte Browser-/OS-Aktionen mit Ownership,
   Emergency Stop und Human Takeover; Event-Feed ist keine Automation.
7. **Provider-Rotation/Kosten**: 402/403/429 getrennt behandeln,
   Kostenmessung und kontrollierte Fallbacks ergänzen.

## Arbeitsbaum

`dist/` ist absichtlich nicht getrackt; die Release-Artefakte werden aus dem
jeweiligen Commit gebaut. Die Submodule sind lokal initialisiert; ein
frischer Checkout braucht
`git submodule update --init rea-video capsule-cinema` für die fünf
Upstream-Tests und die volle 177er-Suite.
