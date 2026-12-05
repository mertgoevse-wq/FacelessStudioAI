# Visual QA — Studio 2.8.0

## Betrachtete Oberfläche

- `docs/mission/studio-signal-ui.png` — 1600×900 Browser-Capture gegen
  `http://127.0.0.1:8123/studio/`; der App-Container füllt die Fläche.
- Geprüft: Media Bin (4 Assets), Program Monitor (Poster, 16:9), Timeline
  (4 Clips, 2 Spuren, 18-Frame-Dissolve-Band, echte Audio-Wellenform),
  Inspector (Clip), Statusleiste, keine Überläufe oder leeren Overlays.
- Receipt/Runtime separat im DOM geprüft: Quell-Preview `2/2 packaged`,
  Clean-Portable korrekt `0/2`; kein
  `undefined`, kein `(s)`, Gains und Render-SHA sichtbar.
- Der Screenshot zeigt den realen Zustand aus `.tmp/preview_data`; die
  Zahlen sind gemessene Projekt-/Renderwerte, keine Platzhalter.

## Multi-Viewport- und Interaktionsprüfung (05.12.2026)

Headless Chromium (Playwright 1.65.3), isolierte Kopie von
`.tmp/preview_data`; Fixture mit 3 Video-Clips und 1 Audio-Clip, 30 fps,
1920×1080. Die Screenshots zeigen den Zustand nach Clip-Drag + Trim + Split:
`docs/mission/ui-qa-1280x720.png`,
`docs/mission/ui-qa-1366x768.png`,
`docs/mission/ui-qa-1920x1080.png`.

| Viewport | Layout | Clip-Drag | Trim | Split | Reload | Konsole |
|---|---|---|---|---|---|---|
| 1280×720 | doc 1280×720, Timeline 720×237, Inspector 312×636 | 0 → 13 f | 60 → 51 f | 4 → 5 Clips | 5 Clips, Werte persistiert | 0 Fehler |
| 1366×768 | doc 1366×768, Timeline 806×237, Inspector 312×684 | 0 → 11 f | 60 → 53 f | 4 → 5 Clips | 5 Clips, Werte persistiert | 0 Fehler |
| 1920×1080 | doc 1920×1080, Timeline 1312×237, Inspector 336×996 | 0 → 6 f | 60 → 56 f | 4 → 5 Clips | 5 Clips, Werte persistiert | 0 Fehler |

Kein horizontaler Seitenüberlauf, keine über den Viewport ragenden Panels,
keine abgeschnittenen Pflichtfelder im Inspector. Die unterschiedlichen
Frame-Deltas folgen aus der Pixel-pro-Frame-Skalierung (2,4× / 2,7× / 4,8×).

Media-Drag&Drop wurde zusätzlich bei allen drei Größen geprüft, allerdings
mit einem synthetischen `DataTransfer` und echten 14.847-B-MP4-Bytes, nicht
mit einem Drag aus dem Windows-Dateimanager: Asset-Zähler 4 → 5 → 6 → 7,
ffprobe 4,0 s / 960×540 / 30 fps, keine Konsolenfehler. Der Drop-Pfad ist
damit funktional belegt; ein echter OS-Dateimanager-Drag bleibt ungetestet.

Grenzfälle (1280×720): Clip-Drag −400 px → Start 0; Trim +400 px → 120
Frames (Asset-Länge); Trim −500 px → 1 Frame; Split mit Playhead **exakt 0**
→ Fallback auf die Clip-Mitte (30 + 30 Frames, Toast „Split at frame 30“),
5 Clips nach Reload (Reload verifiziert). Ein Klick 2 px in den Ruler ergab Playhead Frame 1 und
einen Split 1 + 59; das ist die normale „innerhalb des Clips“-Regel, kein
Fehler. Die absichtliche Überlappung nach dem Maximal-Trim wird korrekt als
„1 timeline issue“ gemeldet. Keine Konsolen- oder Seitenfehler.

**Bestätigte UI-Fehler in diesem Lauf: keine.** Daher wurde in diesem
Schritt kein Produktionscode geändert.

## Früher behobene visuelle Fehler (Referenz)

1. **Monitor wurde durch Video-Intrinsic-Breite gesprengt** — der Player ist
   jetzt explizit auf die Canvas-Proportion begrenzt (`fitProgramFrame`,
   `ResizeObserver`), der Inspector bleibt im Grid.
2. **`[hidden]` wurde von `display:flex` überschrieben** — explizite Regeln
   für Empty-Overlay und Poster; kein „Drop media“-Text über dem Render.
3. **Poster erschien erst nach Play/Seek** — Poster wird jetzt als
   `<img>`-Overlay über dem Video angezeigt und bei Wiedergabe ausgeblendet.
4. **Transition-Zeile brach um** — kompaktes Grid für Label, Frame-Feld und
   Button.
5. **Falsche Pluralisierung** — „1 clip / 2 clips“, „1 transition /
   2 transitions“.
6. **Stale Render nach Timeline-Änderung** — Receipt markiert den Render als
   veraltet, statt ihn als aktuell auszugeben.

## Was der Screenshot nicht beweist

- Keine zeitliche Abfolge von Animationen; der Screenshot ist ein Zustand.
- Keine vollständige Klick-für-Klick-Regression; Dissolve, Undo/Redo und
  Recovery nach Absturz wurden in diesem Lauf nicht erneut geprüft.
- Der Media-Drop wurde synthetisch im DOM ausgelöst, nicht aus dem nativen
  Windows-Dateimanager gezogen.
- Die Multi-Viewport-Prüfung lief headless in Chromium, nicht im nativen
  Edge-App-Fenster; Geräte-Pixel-Ratios und Touch wurden nicht geprüft.
