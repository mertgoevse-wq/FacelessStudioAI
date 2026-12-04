# Quick Start

1. **Start** — `FacelessStudioAI-Portable.exe` doppelklicken.
2. **Projekt** — „Neu“ legt ein Projekt mit Video- und Audio-Spur an.
3. **Clip** — „+ Clip“ fragt Asset-Name und Dauer (Frames bei 30 fps) ab und
   legt den Clip am Ende der ersten Videospur an.
4. **Bearbeiten** — Clip anklicken, Start/Dauer im Inspektor ändern,
   „Änderungen speichern“. „Teilen“ halbiert den Clip, „Übergang markieren“ setzt
   einen Dissolve zum Folgeclip.
5. **Rendern** — „Timeline rendern“ erzeugt ein stummes Struktur-MP4 der
   Timeline (Karten mit Clip-Namen) und spielt es in der Vorschau ab.

Fertige Filme (Commercial, What-if-Doku) stehen oben rechts unter
„Produktionen …“ nur dann zur Wiedergabe bereit, wenn ihre MP4s im Paket
enthalten sind. Ein Clean-Release-Paket enthält diese lokalen Medien nicht;
dann ist der Eintrag deaktiviert und meldet „Keine Produktionsmedien im Paket“.
Ein privater Build kann sie mit `FACELESS_INCLUDE_PRODUCTION_MEDIA=1` stagen.

## Wichtig

- Der Timeline-Render ist ein **Struktur-Preview**, kein cineastischer Export
  und keine KI-Videogenerierung.
- Die Galerien unter `/effects/`, `/templates/` und `/rea/` zeigen lokal
  gerenderte Vorschauen und echte Messwerte.
