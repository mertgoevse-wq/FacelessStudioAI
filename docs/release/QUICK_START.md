# Quick Start — Faceless Studio AI 2.8.0 „Signal“

1. **Start** — `FacelessStudioAI-Portable.exe` doppelklicken oder die
   Startmenü-Verknüpfung nach dem Setup verwenden. Das Studio öffnet sich im
   Edge-App-Fenster.
2. **Medien importieren** — Dateien in den Media Bin ziehen oder
   „Drop media here“ wählen. Unterstützt werden MP4/MOV/MKV/WebM/M4V/AVI,
   MP3/WAV/M4A/AAC/FLAC/OGG/OPUS und PNG/JPG/JPEG/WEBP. Dauer, Auflösung,
   Bildrate und vorhandene Audiospur werden mit `ffprobe` gemessen.
3. **An die Timeline legen** — Asset auswählen, Playhead setzen und
   „Add at playhead“ klicken. Der Clip referenziert die Asset-ID, nicht einen
   Browserpfad.
4. **Bearbeiten** — Clip anklicken; im Inspector Startframe, Quelleinstieg,
   Dauer und Audio-Gain setzen und „Apply changes“ klicken. Clip ziehen
   verschiebt ihn, der rechte Griff trimmt. „Split“ teilt am Playhead.
5. **Dissolve** — den linken Clip auswählen, „Dissolve“ klicken und die
   Frames wählen. Die beiden Clips müssen direkt aneinanderliegen. Der
   Übergang blendet die letzten `T` Frames des ersten mit den ersten `T`
   Frames des zweiten Clips; die Sequenz wird um `T` Frames kürzer.
6. **Rendern** — „Render“ startet einen echten FFmpeg-Multitrack-Job aus dem
   gespeicherten Zustand. Video, Audio, Gain, Dissolves, Overlays und Stills
   werden gerendert; der Program Monitor spielt genau diese MP4. Das Poster
   zeigt den gerenderten Frame; der Tab „Receipt“ zeigt gemessene Dauer,
   Gains, Übergänge, SHA256 und Plan-JSON.
7. **Sequenz** — Titel und Canvas lassen sich im Sequence-Tab ändern
   (der Renderer skaliert/letterboxt). Die FPS können nur geändert werden,
   solange keine Clips existieren.

## Wichtig

- Der Render ist ein **deterministischer FFmpeg-Timeline-Render aus deinen
  importierten Medien** — keine KI-Videogenerierung und kein 4K-Export.
- Nur Dissolve ist als visueller Übergang implementiert; Keyframes,
  Farbkorrektur und Audio-Ducking fehlen.
- FFmpeg/FFprobe müssen im `PATH` liegen; sie sind aus Lizenzgründen nicht
  gebündelt.
- Ein Clean-Release-Paket enthält keine der zwei lokalen Demo-Produktionen.
  Die Studio-Timeline ist davon unabhängig und funktioniert mit eigenen
  Medien. Private Builds können Produktionsmedien mit
  `FACELESS_INCLUDE_PRODUCTION_MEDIA=1` stagen.
- Daten liegen unter `%LOCALAPPDATA%\FacelessStudioAI\` (Datenbank,
  `media/`, `renders/`). Der Uninstaller entfernt die Anwendung, nicht
  automatisch deine Projektdaten.
- Galerien: `/effects/` (21 Effekte), `/templates/` (6 Vorlagen), `/rea/`
  (gemessene Referenzanalyse), `/providers/` (Provider Hub).
