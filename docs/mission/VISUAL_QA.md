# Visual QA — Studio 2.8.0

## Cinema Director · Studio-Arbeitsbereiche (05.12.2026)

Der kanonische `desktop_launcher.py` lief mit isoliertem Datenordner.
Das Edge-App-Fenster wurde gestartet. Die visuelle Prüfung erfolgte im
separaten Playwright-Browser gegen denselben Launcher im Headless-Modus.

- PASS im Browser bei 1280 × 720, 1366 × 768 und 1920 × 1080 für
  Timeline-Drag, Trim, Split, Medien-Drop, Moduswechsel, Aktivität,
  manuelle Synchronisierung und Moduspersistenz nach Reload.
- PASS bei 1280 × 720 für FFmpeg-Render, MP4-Download und Vollbild.
- Die Baseline und Screenshots von Simple und Live Cinema wurden
  betrachtet. In der zweiten Iteration kam eine explizite
  Synchronisierung hinzu. Der Screenshot nach Synchronisierung zeigt
  die neue Spur und den Status des älteren Renders.
- Die native Edge-App zeigte den Studio-Monitor mit dem neuen AURA-Film.
  Windows Computer Use löste die Wiedergabe aus. Ein späterer
  Fensterscreenshot zeigte ein neues Bild bei Timecode 00:00:03:05 und
  den entsprechend verschobenen Playhead. Ein Hinweis der installierten
  Browsererweiterung verdeckte einen Teil des Inspectors.
- Native Windows-DPI mit 125 % und 150 % sowie echter Explorer-Drop
  bleiben offen. Die drei Browser-Viewports bestanden anschließend
  dieselbe Interaktionsmatrix mit dem Server-Sent-Event-Stream.
- Die Browserprüfung des kompakten Layouts nutzte DPR 1,25 und 1,5.
  Beim kleinsten CSS-Viewport 911 × 512 waren Medienleiste, Monitor,
  Render-Steuerung, erster Clip und Statusleiste gleichzeitig sichtbar.
  Undo und Redo wurden in allen drei Standard-Viewports bedient.
  [Kompaktansicht](studio-compact-browser.png) ·
  [Messdaten](browser-scale-evidence.json)

[Baseline 1280 × 720](cinema-director-baseline.png) ·
[Simple 1920 × 1080](cinema-director-simple.png) ·
[Live Cinema 1280 × 720](cinema-director-live.png)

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
mit einem synthetischen `DataTransfer` und echten 3.268-B-Fixture-MP4-Bytes, nicht
mit einem Drag aus dem Windows-Dateimanager: Asset-Zähler 4 → 5 → 6 → 7,
ffprobe 2,0 s / 320×180 / 30 fps, keine Konsolenfehler. Der Drop-Pfad ist
damit funktional belegt; ein echter OS-Dateimanager-Drag bleibt ungetestet.

Grenzfälle (1280×720): Clip-Drag −400 px → Start 0; Trim +400 px → 120
Frames (Asset-Länge); Trim −500 px → 1 Frame; Split mit Playhead **exakt 0**
→ Fallback auf die Clip-Mitte (30 + 30 Frames, Toast „Split at frame 30“),
5 Clips nach Reload (Reload verifiziert). Ein Klick 2 px in den Ruler ergab Playhead Frame 1 und
einen Split 1 + 59; das ist die normale „innerhalb des Clips“-Regel, kein
Fehler. Die absichtliche Überlappung nach dem Maximal-Trim wird korrekt als
„1 timeline issue“ gemeldet. Keine Konsolen- oder Seitenfehler.

**Bestätigte UI-Fehler in diesem Lauf: keine.** Der Lauf wurde später mit
dem versionierten Harness `scripts/qa/studio_ui_check.py` reproduziert
(Exit 0, dieselben Messwerte). Der jüngste Lauf nutzte einen leeren
Datenordner und die getrackten FFmpeg-Fixtures aus
`scripts/qa/make_fixtures.py`, nicht `.tmp/preview_data`. Die danach
implementierten Storage- und Provider-Funktionen ändern die Timeline-UI nicht.

## Storage & Performance (05.12.2026)

Die Provider-Seite (`/providers/`) wurde bei 1280×720 im echten Server
geöffnet. Der neue Abschnitt zeigt echte Laufwerkswerte, den konfigurierbaren
Storage-Root, Cache-Limit, Temp-Alter, Warnungen und die begrenzten
Cleanup-Aktionen; die Kategoriepfade werden aus der API angezeigt und sind
über die API einzeln setzbar. Geprüft: kein horizontaler Überlauf, keine
Konsolen-/Seitenfehler, Speicherstatus und Pfade werden aus der API geladen.
Screenshot: `docs/mission/storage-settings-1280.png`.

## Provider-Fähigkeiten und strikte Kostenpolicy (05.12.2026)

Die Provider-Seite wurde mit der echten isolierten Studio-API bei 1280×720
geöffnet, nachdem die 8-Modell-Stichprobe persistiert war. Zu sehen sind:
16 Modelle, für jedes Modell ein `Free`-Badge sowie getrennte
`Text`-/`JSON`-/`Stream`-Badges. `kilo-auto/free` zeigt unterstützt,
`scaledown/toolcall:free` sichtbar `nicht unterstützt`,
`baidu/ernie-5.5-flash-preview:free` `ungetestet`, bei
`stealth/tinsel-alpha` Text unterstützt und JSON `ungetestet`; die
Zusammenfassung meldet 6 Text geprüft, 5 JSON unterstützt,
1 JSON nicht unterstützt, 2 JSON unbestimmt, 0 durch Kostenpolicy gesperrt
und 9 ungetestet.
Checkbox für unbekannte Preise und Probe-Button sind vorhanden; keine
Konsolen- oder Seitenfehler, kein horizontaler Überlauf.

Screenshot: `docs/mission/kilo-free-capabilities-1280.png` (Full Page,
1280×2012), Messwerte:
`docs/mission/kilo-free-capabilities-ui-2026-12-05.json`.

## Studio-Timeline erneut nach Provider-Härtung (05.12.2026, 17:07)

Der versionierte Harness lief auf einem frischen isolierten Server (Port
8137, eigener Datenordner, getrackte FFmpeg-Fixtures) nach den
Provider-Änderungen erneut. Ergebnis: **3/3 Viewports bestanden**, jeweils
Drag/Trim/Split/Reload und synthetischer Media-Drop:

| Viewport | Drag | Trim | Split | Reload | Drop | Konsole/Page |
|---|---|---|---|---|---|---|
| 1280×720 | 0 → 13 f | 60 → 51 f | 4 → 5 Clips | 13 f / 5 Clips | 4 → 5 Assets | 0/0 |
| 1366×768 | 0 → 11 f | 60 → 53 f | 4 → 5 Clips | 11 f / 5 Clips | 5 → 6 Assets | 0/0 |
| 1920×1080 | 0 → 6 f | 60 → 56 f | 4 → 5 Clips | 6 f / 5 Clips | 6 → 7 Assets | 0/0 |

Keine Layoutprobleme, kein horizontaler Überlauf. Belege:
`docs/mission/studio-ui-qa-2026-12-05.json`,
`docs/mission/ui-qa-1280x720.png`, `docs/mission/ui-qa-1366x768.png`,
`docs/mission/ui-qa-1920x1080.png`.

Der Screenshot dokumentiert den realen Füllstand nach der sicheren
Cache-Bereinigung: **2,9 GiB frei von 475,7 GiB (99,4 % belegt)**. Vor der
Bereinigung lagen während der Prüfung zeitweise nur rund 0,55–0,8 GiB frei
(100 % belegt). Das sind keine Beispielwerte. Die Storage-API
wurde zusätzlich mit virtuellen Laufwerken (10 GiB frei bzw. 100 MiB frei)
getestet, damit Preflight und HTTP 507 deterministisch belegt sind.

## Kilo-Free-Provider-UI (05.12.2026)

Der Provider Hub wurde bei 1280×720 gegen die laufende Studio-API geprüft.
Nach **Connect + Health + Discovery** zeigt die Karte `anonym · Free`;
Inferenztest (`PONG`), Streaming (`Streaming OK: PONG`, 8–12 SSE-Events) und
JSON-Test (`{"status":"ok","provider":"kilo"}`) setzen den Badge auf
`verfügbar · Free`. Ein absichtlich simulierter HTTP-402 wird als
`nicht verfügbar` mit sichtbarer Fehlermeldung angezeigt; es wird kein Erfolg
vorgetäuscht. Belege: `docs/mission/kilo-free-ui-2026-12-05.json`,
`docs/mission/kilo-free-provider-1280.png`,
`docs/mission/kilo-free-unavailable-1280.png`. Der Check ist als
`scripts/qa/provider_ui_check.py` versioniert und nutzt einen echten
1280×720-Viewport; die Screenshots sind Full-Page (1280×2144 bzw. 1280×2191),
was im Evidence-JSON getrennt ausgewiesen ist.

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
6. **Provider Hub: versteckte Modellaktionen sichtbar** — `.actions`
   überschrieb das `hidden`-Attribut; eine globale `[hidden]`-Regel behebt
   das. Zahleneingaben erbten außerdem den hellen Browser-Stil und wurden in
   das Dark-Theme aufgenommen (Screenshot erneuert).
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
- Der Storage-Screenshot prüft die Provider-Einstellungsseite, nicht das
  native Settings-Fenster der paketierten Anwendung.
- Die 40-RPM-Grenze ist ein lokaler Scheduler-Test; NVIDIA antwortete live
  weiterhin mit 403.
