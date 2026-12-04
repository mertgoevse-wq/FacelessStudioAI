# Release Notes — 2.7.0 (04.12.2026)

## Neu

- **Studio ist real angebunden**: Projekte, Spuren, Clips, Übergänge (Marker im Karten-Preview) und
  Revisionen liegen in SQLite (`studio_state.db`). Die Oberfläche zeigt keine
  statischen Demo-Clips mehr.
- **Timeline-Render**: echter FFmpeg-Job aus dem Timeline-Zustand, mit
  Fortschritt, Fehlerbehandlung und Wiedergabe in der Vorschau.
- **Agenten-Flotte** zeigt ausschließlich serverseitige Events; keine
  simulierten Fortschrittsbalken.
- **Provider-Status** im Studio kommt aus dem Credential Store.
- **Produktionsauswahl** im Viewport für fertige Filme.
- **Responsive Layout** für 880–1600 px Fensterbreite.
- **21 Effekte**, **6 Templates**, **REA-Analyse** mit VIDEO.md und
  Reconstruction Blueprint.
- **Studio Gym**: 12 Aufgaben, Demonstrationen, Dataset-Registry,
  Champion-Challenger mit Audit und Rollback.
- **Windows-Artefakte**: Portable-EXE, Portable-ZIP, Setup-SFX,
  Prüfsummen und Build-Manifest.

## Produktionen

- `aura_one_commercial.mp4` — 16,708 s, 1080×1920, 24 fps, −20,0 LUFS,
  prozedurale Motion Graphics, kein KI-Video.
- `what_if_slow_earth.mp4` — 120,208 s, 1080×1920, 24 fps, −16,3 LUFS,
  6 erkannte Shots, prozedurale Motion Graphics mit SAPI-Narration.

## Behobene Fehler

- `drawbox` nutzte `h` statt `ih` für Bildkoordinaten → Layouts waren
  verschoben.
- `drawtext`-Ausdruck `iw-260` ist ungültig (drawtext nutzt `w`) →
  Render-Abbruch.
- Doppelte Anführungszeichen in einer Template-Filterkette.
- Audio-Padding der What-if-Kapitel war kürzer als das Video → Drift und
  `-shortest`-Kürzung; jetzt exakt auf die Kapiteldauer gepolstert.
- Studio-Vorschau zeigte den Platzhalter über dem Video (`[hidden]` von
  `display:flex` überschrieben).

## Grenzen

Siehe `KNOWN_LIMITATIONS.md`. Insbesondere: keine KI-Videogenerierung, keine
automatische REA-Rekonstruktion, kein Fine-Tuning, unsignierte Builds.
