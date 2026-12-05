# Benutzerhandbuch — Faceless Studio AI 2.8.0

## Oberfläche

- **Kopfzeile** — Sequenzname, Canvas/Rate/Revision, „New sequence“,
  „Manifest“ und „Render“.
- **Media Bin** — importierte Video-, Audio- und Bildassets mit gemessener
  Dauer, Auflösung und Bildrate. „Drop media here“ öffnet den Dateidialog;
  „Add at playhead“ legt das ausgewählte Asset an der Playhead-Position an.
- **Program Monitor** — spielt den letzten echten Render. Das Poster-Frame
  ist sichtbar, bevor Wiedergabe oder Seek startet; die Transportleiste zeigt
  Timecode, Dauer und Mute.
- **Timeline** — Video-/Audiospuren, Lineal, Playhead, Clip-Auswahl,
  Trim-Griffe und Dissolve-Bänder. Der Status unten zeigt Clip-/Spuranzahl,
  Dauer und Integritätsprobleme.
- **Inspector** — Clip-Tab (Quelleinstieg, Dauer, Gain, Teilen, Löschen),
  Sequence-Tab (Titel, Canvas, FPS, Dauer) und Receipt-Tab (letzter Render).
- **Statusleiste** — Engine, Version, lokale Datenhaltung, Quellen- und
  Revisionsanzahl.

## Medien importieren

1. Datei in den Media Bin ziehen oder „Drop media here“ wählen.
2. Unterstützt: MP4/MOV/WebM, WAV/MP3/M4A, PNG/JPG.
3. Der Import misst mit `ffprobe`; Dauer, Auflösung und Bildrate stammen aus
   der Datei, nicht aus dem Dateinamen.
4. Asset auswählen, Playhead setzen, „Add at playhead“ klicken. Der Clip
   referenziert die Asset-ID, nicht einen Browserpfad.

## Timeline bearbeiten

| Aktion | Wirkung |
|---|---|
| Clip auswählen | Inspector zeigt Quelleinstieg, Dauer und Gain |
| Clip ziehen | verschiebt den Clip auf der Spur |
| Rechten Clip-Rand ziehen | trimmt die Dauer |
| „Split“ | teilt am Playhead; der Quelleinstieg des rechten Teils wird korrekt fortgeschrieben |
| „Dissolve“ | blendet zwei angrenzende Clips; Dauer in Frames wählbar |
| „Delete“ | entfernt Clip und zugehörige Übergänge |
| Gain-Slider | setzt den Audio-Gain in dB; „Apply changes“ schreibt die Revision |
| „Track“ | legt eine neue Video-/Audiospur an |
| Zoom ± | ändert die Timeline-Skalierung |

Ein Dissolve benötigt zwei **angrenzende** Clips auf derselben Spur. Die
letzten `T` Frames des Ausgangsclips und die ersten `T` Frames des Folgeclips
werden geblendet; die Sequenz wird um `T` Frames kürzer. Nicht angrenzende
oder doppelte Übergänge lehnt die API ab.

## Rendern und prüfen

„Render“ startet einen echten FFmpeg-Job aus dem gespeicherten
Timeline-Zustand. Der Job rendert Video, Audio, Dissolves, Overlays und
Stills und legt eine MP4 plus Poster und Plan-JSON ab. Der Program Monitor
spielt genau diese MP4. Das Receipt zeigt:

- Status und Dauer
- Anzahl Übergänge und kollabierte Frames
- Gains und Spuren
- SHA256 und Render-ID
- Plan-Datei als nachvollziehbare Evidenz

Bei einem Fehler bleibt der vorherige Render sichtbar; die Statusleiste und
der Toast nennen die Ursache. Ein neuer Render ersetzt den vorherigen.

## Sequenz und Manifest

Im Sequence-Tab lassen sich Titel und Canvas (z. B. 1080×1920) ändern; der
Renderer skaliert und letterboxt die Clips auf das neue Format. Die FPS
lassen sich nur ändern, solange keine Clips existieren. „Manifest“ lädt den
vollständigen Projektzustand als JSON herunter.

## Tastatur

- `Space` — Play/Pause
- `←` / `→` — ein Frame zurück/vor
- `Delete` / `Backspace` — ausgewählten Clip löschen

## Daten

Medien, Datenbank und Renders liegen unter
`%LOCALAPPDATA%\FacelessStudioAI\`. Der Uninstaller entfernt die Anwendung,
aber nicht automatisch deine Projektdaten; sichere den Datenordner vor einer
Deinstallation, wenn du ihn behalten willst.
