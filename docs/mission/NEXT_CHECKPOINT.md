# Next Checkpoint — 2.8.0 „Signal“

Stand: 05.12.2026. Arbeitsbaum vor dem lokalen Commit; `dist/` ist nicht
getrackt und wird aus dem jeweiligen Commit neu gebaut.

## Verifizierter Zustand

- Kanonischer Einstieg: `desktop_launcher.py`; `Start-Studio.ps1` ist ein
  dünner Wrapper. Kein zweiter Server-Startpfad.
- **193 Tests** grün (`pytest tests --ignore=tests/test_capture_github.py`),
  **40** fokussierte Studio-/Timeline-/Build-/Capsule-Tests grün, Ruff grün.
- Echte Medien-Timeline: Import per `ffprobe`, Video-/Audioclips, Dissolve
  mit Ripple, Gain in dB, Source-In, Still-Images, Overlay-Spur.
- FFmpeg-9-Renderer mit `-/filter_complex <datei>`, Poster, Plan-JSON,
  SHA256; Program Monitor spielt den echten Render.
- Portable-Smoke: 3,6-s-Render, 12-Frame-Dissolve, Mittenpixel
  **126/0/128**, AAC-Tonspur, Poster, −6-dB-Gain.
- Isolierter Setup-Zyklus: Setup → Installation → Registry/Shortcut →
  Uninstaller → vollständige Entfernung, alle 16 Checks grün.
- Capsule-Shim: `art_motion` 0 Fehler; 12/18 Upstream-Capsules sauber,
  5 Warnungen, 1 echter Fehler; `studio_render_receipt.capsule` erzeugt und
  mit 0 Fehlern/0 Warnungen validiert.
- SBOM: 34 Laufzeitpakete, 65 Paket-Lizenzdateien, 66 Dateien in `licenses/`
  im Clean-Archive-Build (65 Texte + README).

## Offen / nächste Schritte (priorisiert)

1. **Clean-Build aus `git archive`** des lokalen Commits in neuer
   Build-only-venv; Portable/ZIP/Setup-Hashes und Smoke erneut prüfen.
2. **Echte Produktionsmedien** optional paketieren und den
   `available`-Pfad mit gelieferten MP4s testen; aktuell 0 verfügbar.
3. **Weitere Übergänge/Effekte**: Wipe, Speed-Ramp, Keyframes, Farbkorrektur,
   Audio-Ducking; erst nach Bedarf und mit eigenen Pixeltests.
4. **Capsule-Provider-Lauf** mit autorisiertem Budget und vorhandenen
   Providern; die lokale Paketgenerierung ist bereits belegt.
5. **Upstream-Capsule-Befunde** an das Upstream-Projekt melden, nicht lokal
   stillschweigend ändern.
6. **Interaktive Installer-Prüfung** auf einem separaten Windows-Benutzer
   mit echten Dialogdialogen; der Silent-Zyklus ist belegt.

## Arbeitsbaum

`dist/` ist absichtlich nicht getrackt. Submodule sind lokal initialisiert;
ein frischer Checkout braucht
`git submodule update --init rea-video capsule-cinema` für die
Upstream-Tests.
