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

## Behobene visuelle Fehler in diesem Lauf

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
- Keine vollständige Klick-für-Klick-Regression und keine Prüfung bei allen
  Viewport-Größen.
- Das native Edge-App-Fenster der EXE wurde nicht abgelichtet; geprüft wurde
  der Server im Browser.
