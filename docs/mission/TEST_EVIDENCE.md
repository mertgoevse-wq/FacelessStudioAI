# Test Evidence — 2.8.0 „Signal“

Alle Kommandos mit `PYTHONPATH=".;scripts"` und
`PYTHONIOENCODING=utf-8` im Projekt-venv. Zahlen aus tatsächlich
ausgeführten Läufen.

## Neurale Lokalstimme, Pacing und Master · 08.12.2026

- **Engine:** `piper-tts 1.9.0` mit onnxruntime 1.32.0 (CPU) und gebündelten
  espeak-ng-Phonemen; kein Netzwerk während der Synthese. Stimme
  `piper:de_DE-thorsten-medium` (Thorsten-Voice, CC0, 22.050 Hz), Modell
  63.149.190 Bytes, SHA256 `2d98b40baac55e4206f64114110a3474807e26440b80d465cd202af1e95be5e0`.
- **Synthese:** 245 Zeichen in 14,734 s; satzweise Synthese mit Pausen an
  Satzzeichen (170–520 ms) und Absätzen (+220 ms), leichte deterministische
  Tempo-Variation. Der Take ist 48-kHz-Mono-PCM und wird per FFmpeg
  (Highpass, De-Esser, Kompressor, zweipassiges EBU R128) auf **−16,10 LUFS**
  und **−1,50 dBTP** (Ziel −16 ±0,5) gemastert.
- **Vergleich:** Derselbe Text mit Windows SAPI (Hedda) ergab 18,408 s bei
  22.050 Hz und −20,95 LUFS / −1,96 dBTP (LRA 1,3); die neurale Aufnahme
  hat 48 kHz, LRA 2,0 und nutzt ein neuronales Stimmmodell statt der
  SAPI-Klangbibliothek.
- **UI:** `GET /api/studio/narration/voices` liefert fünf installierte neurale
  Stimmen (vier Deutsch, eine Englisch) plus zwei SAPI-Stimmen. Die Oberfläche
  bleibt auf „Automatic“, damit der Server die Stimme je Skriptsprache wählt;
  ein englisches Skript löste im direkten Aufruf `piper:en_US-ljspeech-high`
  auf (4,017 s/48 kHz/−16,19 LUFS, öffentliche LJSpeech-Daten).
  Der Button „Replace local narration“ im Crew-Panel löste
  `POST .../narration` aus (HTTP 201); die Statuszeile meldete
  „Narration placed 0–14.73s (neural voice). Shots retimed from 433 to
  442 frames“.
- **Timeline/Render:** Revision 5, 442 Frames bei 30 fps; Bild von 433 auf
  442 Frames retimed, kein Trim. `render_aca9d45a8a.mp4`: 1080×1920 H.264,
  AAC 48 kHz stereo, 14,733 s, 5.081.095 Bytes, SHA256
  `aab2a72209f6a7d98d1edc9ba19663a4dd11217553c9089743c01119a173e61d`,
  gemessen **−16,10 LUFS / −4,50 dBTP**.
- **Wiedergabe:** Der Monitor lud den Render (`readyState=4`, vollständig
  gepuffert) und spielte ihn unmuted bis `ended=true` bei 14,733 s;
  288 präsentierte Videoframes, 0 verworfen. Der Browser-Tab war im
  Hintergrund (`visibility=hidden`), daher wurde `play()` nach einem
  fokussierten Klick auf den Monitor direkt aufgerufen.
- **Ein-Prompt-Produktion:** Projekt `proj_3347ca591275` („Hafenlicht
  Kurzfilm“), Briefing ohne Vorlage, `image_style=cards`, Narration an. Die
  Crew lieferte 5/5 Rollen, das Bild bekam fünf Storyboard-Karten, die
  Narration kam automatisch als neurale Stimme (`piper`), das Bild wurde von
  420 auf 393 Frames retimed und der Render lief durch. Der erste Render
  `render_4c590afd05` sprach jedoch einen Timecode („00–0:02)“) an, weil die
  Label-Bereinigung vor der Timecode-Bereinigung lief. Nach dem Fix wurde der
  Take mit dem bereinigten Writer-Text neu erzeugt (`asset_6c491118ad5c`,
  13,1316 s, 48 kHz, −16,20 LUFS, −1,50 dBTP) und neu gerendert:
  `render_c1a7d671cb`, 1080×1920 H.264/AAC 48 kHz stereo, 13,100 s,
  440.192 Bytes, SHA256
  `7cdcf4afdb6ea8c532d59fd4d0cf7526cd9e1e2082a1240a206f594dfd28ff71`,
  gemessen **−16,21 LUFS / −4,51 dBTP**. Der defekte erste Render bleibt als
  Vergleichsdatei liegen und wird nicht als Ergebnis gewertet.
- **A/B der Spuren:** Der alte SAPI-Film `render_b7870d660e.mp4` (18,4 s) und
  die neue neurale Fassung `render_aca9d45a8a.mp4` (14,733 s) liegen beide im
  Render-Ordner; die Pegel- und Dauerwerte sind gemessen, ein Hörurteil gab es
  in diesem Lauf nicht.
- **Fallback-Härtung:** Ein Absturz der Neural-Engine (`RuntimeError`) wird als
  `VoiceError` weitergereicht und löst bei „Automatic“ den SAPI-Fallback aus;
  dabei wird nie eine `piper:`-ID an SAPI gegeben, sondern die
  sprachpassende SAPI-Stimme (`_sapi_voice_for`). Beide Fälle sind durch Tests
  abgedeckt (Engine-Crash, SAPI-Voice-Argument).
- **Tests:** 22 Tests in `tests/studio/test_voice.py` (Voice-Discovery,
  Qualitätsreihenfolge, fehlende Engine, Satztrennung inkl. „z. B.“, „3.
  Oktober“, „3. Mal sehen“, „Nr. 5.“ und schließenden Anführungszeichen,
  Rate-Mapping, Pacing, Mastering-Kette und -Fallback, Sprachwahl,
  automatischer SAPI-Fallback mit echter SAPI-ID, ausdrücklich gewählte Stimme
  ohne stillen Fallback, Engine-Crash als `VoiceError`, Routing) und 20 Tests
  in `tests/studio/test_narration.py` inklusive Label-plus-Timecode und
  fetten Labels, deutschen Sprechernamen und `C#`. Volle Suite: **403 passed, 7 deselected in 70,28 s**.
  [Nachweis](neural-narration-2026-12-08.json)

## Sprechertext, SAPI-Narration und MCP-Modell-Turn — 06.12.2026

- `pytest tests -q -p no:cacheprovider`: **337 passed, 7 deselected** in
  54,72 s (finaler Lauf nach den Audit-2-Fixes und der Take-Benennung). Der erste Narration-Flow lief
  bei 334; drei Regressionstests kamen danach hinzu. Davon **12 fokussierte
  Narrationstests** in `tests/studio/test_narration.py`: Voiceover-Auswahl,
  Label-/Timecode- und Surrogat-Bereinigung, SAPI-Import, Trim auf den
  Bildschnitt, freie Tonspur, Regeneration, Regeneration nach Undo,
  Ersetzen eines geteilten Takes, stale Revision, fehlendes SAPI, die beiden
  Control-Werkzeuge sowie die Ablehnung einer mehrdeutigen Route und einer
  abgeschnittenen Modellantwort. Ruff clean; `node --check` für `app.js`,
  `production-draft.js` und `workspaces.js` clean; der geteilte SAPI-Helfer
  erzeugte eine 104.514-Byte-WAV. Neue Takes tragen einen UTC-Zeitstempel im
  Asset-Namen (`Narration <draft8> <stamp>.wav`); die Take-Zuordnung nutzt
  weiterhin nur das Draft-Präfix.
- **Neues Briefing, echte Crew:** `proj_59fbff6516e6`, erster Draft
  `c4a593b59ed04f10aa1b2ef1f4bbdabe` mit 5/5 Rollen über NVIDIA NIM und
  Pollinations, beide Paare überlappend, alle `cost_status=free`. Der finale
  Flow nutzte den neuesten Draft `d0b3acb32d1f4ba7a7bc3c1e45a41c26`
  (3/3 Rollen über NVIDIA NIM, ebenfalls frei) aus einem zweiten
  Bäckerei-Briefing.
- **Sprechertext:** Der Draft liefert den Writer-Voiceover als editierbaren
  Default: „Warm light rests on the loaf; flour dust lifts as the shutter
  opens.“ Im Browser wurde er zu „Warm light on the scored loaf. Flour dust
  rises as Hearth opens its shutter.“ geändert.
- **SAPI:** Windows-SAPI/pyttsx3 erzeugte lokal eine **6,632472 s** lange
  PCM-WAV (`pcm_s16le`, `asset_4be4b30471d6`). `ffprobe` über die
  ausgelieferte URL bestätigte Dauer und Audiostream. Der normale
  Medienimport legte das Asset in der Mediathek an.
- **Platzierung:** Clip `96ddfa7c-fdbf-416b-875a-a2ec421cb492` liegt auf
  einer freien Tonspur bei Frame 0 mit **198 Frames**. Die vier Bildkarten
  (450 Frames / 15,0 s) behielten Clip-IDs, Start, Dauer und Spur; die
  Sequenzlänge blieb 450 Frames. Ein Undo (Revision 8) entfernte die
  Platzierung vollständig, ein Redo (Revision 9) stellte sie wieder her.
- **Render und Wiedergabe:** 15,0 s H.264 + AAC,
  `render_a869179cf0.mp4`, 391.651 Bytes,
  SHA256 `ef2b41d8a93590f728edb4ac6e50874e2e6f6928d216e91423bb9ef985cbb031`.
  Der Programmmonitor spielte den Render; `currentTime` erreichte 1,456862 s,
  `paused=false`, 41.590 dekodierte Audiobytes. 0 Console-/Page-Errors.
- **Layout:** Der neue Narrator-Bereich bestand bei **1280×720, 1366×768 und
  1920×1080** ohne horizontalen Überlauf, mit sichtbarem, editierbarem
  Textfeld und 0 Console-/Page-Errors.
- **MCP-Modell-Turn:** Der Stdio-Bridge-Katalog meldete 12 Werkzeuge.
  `studio.model_turn` mit `provider_id=nvidia_nim` und dem DPAPI-Schlüssel
  antwortete **PONG** in 1.767 ms mit `cost_status=free`. Der ausgeschriebene
  Default von **512** Tokens wurde ohne eigene `max_tokens`-Angabe erneut
  live geprüft: PONG in 2,986 s, ebenfalls frei. Ein nicht angepinnter Lauf
  landete bei anonymem Pollinations und ist nicht als authentifiziert
  gezählt. Eine ChatGPT/Codex-autorisierte Sitzung bleibt ohne echte
  Nutzerfreigabe ungeprüft.
- **Audit-Regression, Undo → neue Ausgabe:** Take A, Take B, Undo, Take C
  über den MCP-Stdio-Client auf `proj_9226b0bf5068` (Revisionen 6→7→8→9→10).
  Nach C lag genau **ein** Audioclip auf der Tonspur, die vier Bildclips und
  450 Frames blieben unverändert. Ein zweiter Test teilt einen Take und prüft,
  dass beide Hälften ersetzt werden. [MCP-Narration](narration-mcp-receipt-2026-12-06.json)
- **Live-Trim:** Ein 74-Wörter-Take über MCP erzeugte ein 33,3002 s langes
  Asset und wurde live auf **450 Frames** gekürzt (549 Frames entfernt); die
  vier Bildclips und 450 Frames blieben unverändert.
  [Live-Trim](narration-trim-live-2026-12-06.json)
- **UI-Abgleich:** Im Browser bei 1280×720 zeigte Undo „Narration is not on
  the timeline“ und **Generate local narration**; Redo zeigte wieder die
  Platzierungsnotiz und **Replace local narration**. 0 Console-/Page-Errors.
  Im Professional-Bereich lief der Project-Event-Stream; eine externe
  MCP-Narration erschien ohne Reload. Nach Undo auf einen älteren Take zeigte
  die Seite „An earlier take is on the timeline“ und **Replace**; die eigene
  Redo/Undo-Folge wechselte ohne Reload zwischen 450 und 115 Frames.
  [UI-Beleg](narration-ui-reconcile-2026-12-06.json)
- **Finaler Render nach dem Audit:** Der Layout-Lauf machte den letzten Render
  revisionsfremd. Ein neuer Render bei Revision 11 (`render_2c7b76611d`)
  lieferte erneut 391.651 Bytes und denselben SHA256 wie der frühere
  15-s-Render; unabhängiges `ffprobe` bestätigte je 15,0 s H.264 und AAC.
- **Belege:** `docs/mission/narration-flow-2026-12-06.json`,
  `docs/mission/narration-flow-2026-12-06.png`,
  `docs/mission/narration-layout-2026-12-06.json`,
  `docs/mission/narration-mcp-2026-12-06.json`,
  `docs/mission/narration-mcp-2026-12-06.raw.jsonl`,
  `docs/mission/narration-mcp-receipt-2026-12-06.json`,
  `docs/mission/narration-mcp-receipt-2026-12-06.raw.jsonl`,
  `docs/mission/narration-mcp-default-2026-12-06.json`,
  `docs/mission/narration-mcp-default-2026-12-06.raw.jsonl`,
  `docs/mission/narration-trim-live-2026-12-06.json`,
  `docs/mission/narration-trim-live-2026-12-06.raw.jsonl`,
  `docs/mission/narration-ui-reconcile-2026-12-06.json`,
  `docs/mission/narration-draft-bakery-2026-12-06.json`.
- **Harness-Korrekturen vor dem finalen Lauf:** eine Playwright-Frist war in
  Sekunden statt Millisekunden gesetzt, und die Clip-Dauer wurde gerundet
  statt wie der Server abgerundet. Beide Fehler betrafen nur den Prüfer; nach
  der Korrektur lief der komplette Flow einmal fehlerfrei durch.

## Automatisierte Suite

| Lauf | Ergebnis | Zeit |
|---|---|---|
| `pytest tests -q` (05.12.2026, final inkl. Storage/Kilo/Policy/QA) | **310 passed**, 7 network-deselected | 47,72 s |
| früherer Lauf `pytest tests --ignore=tests/test_capture_github.py` | **193 passed**, 0 skipped | 42,58 s |
| `pytest tests/studio tests/timeline tests/test_build_windows.py tests/test_capsule_cinema.py` | **41 passed** | 11,10 s |
| `pytest tests/studio/test_media_render.py` | **7 passed** | 6,93 s |
| `ruff check scripts tests` | All checks passed | — |

Die volle Suite enthält die 5 Upstream-Tests, weil die Submodule lokal
initialisiert sind. Im frischen `git archive` ohne Submodule:
**188 passed, 5 skipped**; die Skips werden nicht als bestanden
gezählt. Die Capture-Suite ist opt-in und wurde nicht ausgeführt.

## Echte Medien-/Render-Evidenz

- Dissolve: Rot → **RGB 125/0/126** → Blau; Dauer 3,6 s; 12 Frames
  kollabiert.
- Gain: `sine`-Quelle ca. −18 dBFS; −12-dB-Render messbar leiser.
- Audio-Clip an Frame 30: erste 0,6 s **< −55 dB**, ab 1,2 s **> −40 dB**
  (echter `adelay`-Test, nicht nur ein Planfeld).
- Source-In, Overlay-Spur, Still-Image und Bounds: eigene Tests.
- Program Monitor spielt den gerenderten MP4; Poster wird erzeugt.
- Portable-Smoke auf `dist/FacelessStudioAI-Portable.exe`: Health OK,
  21 Effekte, 6 Templates, 3 echte Assets, 12-Frame-Dissolve, −6 dB Gain,
  Render **done** 3,6 s / **72.112 B**, Mittenpixel **126/0/128**, **AAC**,
  Poster **3.283 B**, Port geschlossen.
- Clean-Release: 2 Produktions-Manifeste, 0 gepackte Medien,
  `available=false`/`url=null`/`missing_reason=media_not_packaged`.

## Live-8080 und echter Crew-Draft (05.12.2026)

- Der alte 8080-Server wurde nach Prüfung von zwei Projekten ohne aktiven
  Draft und mit ausschließlich abgeschlossenen Renders beendet und aus dem
  aktuellen Quellstand neu gestartet; AURA auf 64474 blieb unangetastet.
- Rollenmatrix: HTTP 200, 12 Rollen, 11 Provider, 121.303 Zuordnungen.
- UI-Harness auf 8080: 3/3 Viewports bestanden, 0 Console-/Page-Fehler;
  Drag/Trim/Split/Reload und Drop wie in der Tabelle oben, bei 1280 zusätzlich
  Render/Download/Fullscreen. Rohwerte:
  `docs/mission/ui-qa-2026-12-05-8080/ui_check.json`.
- Casting-Panel: 11 Provider-Karten, 91 Rollen-Chips, 100 Assignment-Zeilen
  (davon 25 Writer-Zeilen); Flow-Handoff HTTP 200, Clipboard enthält den Brief,
  Popup endet auf `flow.google.com/`. `docs/mission/casting-flow-8080-2026-12-05.json`.
- Echter paralleler Draft: 5/5 Rollen, NVIDIA NIM + Pollinations, beide Paare
  zeitlich überlappend, persistiert, alle `cost_status=free`, kein gemeldeter
  Preis. `docs/mission/live-parallel-draft-2026-12-05.json`.
- Reproduzierbar mit `scripts/qa/live_crew_draft.py`; zwei anschließende
  getrackte Läufe bestanden 5/5 Rollen und das exakte Paar NVIDIA NIM +
  Pollinations:
  `docs/mission/live-parallel-draft-repro-2026-12-05.json` und
  `docs/mission/live-parallel-draft-stability-2026-12-05.json`.
- Casting/Flow: `scripts/qa/casting_flow_check.py` belegt 11 Karten, 91 Chips,
  100 Assignment-Zeilen, Clipboard-Prompt und `flow.google.com`-Popup ohne
  Console-/Page-Fehler.
- Der frühere Crew-Versuch brach nach zwei Ergebnissen ab; die Diagnose zeigte
  einen unvollständigen Kamera-Rollenaufruf. Leere/`length`-Antworten werden
  jetzt auf dem nächsten freien Ziel wiederholt. Der Fehlversuch bleibt separat
  dokumentiert: `docs/mission/live-parallel-draft-failed-2026-12-05.json`.

## Installer

- `scripts/verify_installer.py --setup dist/FacelessStudioAI-Setup.exe`:
  **16/16 Checks** grün, inkl. `licenses_installed`, `sbom_installed`,
  Uninstaller-Exit 0, Installationsordner, Verknüpfung und Registry-Key
  entfernt, keine Temp-Reste.
- Zusätzlich echtes `dist/FacelessStudioAI-Setup.exe --silent` mit
  umgeleitetem Installationsordner, Startmenü und HKCU-Test-Key:
  Exit 0 ohne Elevation, Installation erfolgreich, Uninstaller Exit 0,
  Installationsordner und Registry-Key entfernt.
- Eine interaktive Doppelklick-Installation mit echten Dialogen wurde nicht
  ausgeführt.

## Capsule

- `art_motion`: **0 Fehler** nach Windows-Pfad-Shim (nur in-memory).
- 18 Upstream-Capsules: **12 sauber**, **5 nur Warnungen**, **1 echter
  Fehler** (`x_lai_animal_fable`, Capability-Subset).
- `artifacts/capsules/studio_render_receipt.capsule`: Creator Exit 0,
  Validator **0 Fehler/0 Warnungen**.

## UI

- `docs/mission/studio-signal-ui.png` (1600×900): Media Bin, Monitor mit
  Poster, Timeline mit Dissolve und echter Audio-Wellenform, Clip-Inspector.
- Receipt/Runtime separat im DOM: Quell-Preview mit zwei Demo-Medien
  `Productions 2/2 packaged`; Clean-Portable korrekt `0/2 packaged`
  (`media_not_packaged`). Gains/Render-SHA sichtbar, kein `undefined`,
  kein `(s)`.
- **Multi-Viewport (05.12.2026)**: 1280×720, 1366×768 und 1920×1080 gegen
  eine isolierte Datenkopie; Clip-Drag 0 → 13/11/6 Frames, Trim 60 → 51/53/56
  Frames, Split 4 → 5 Clips, Reload mit persistierten Werten. Kein
  Seitenüberlauf, keine Konsolen- oder Seitenfehler. Screenshots:
  `docs/mission/ui-qa-*.png`. Der Lauf wurde nach den Storage-Änderungen mit
  dem versionierten Harness `scripts/qa/studio_ui_check.py` erneut ausgeführt
  (Exit 0); Rohwerte in
  `docs/mission/ui-qa-harness-2026-12-05.json`. Der jüngste Lauf startete mit
  leerem Datenordner, erzeugte die Medien mit `scripts/qa/make_fixtures.py`
  und brauchte kein `.tmp/preview_data`.
- Media-Drag&Drop (synthetisches `DataTransfer`, echte MP4-Bytes): bei
  1280×720, 1366×768 und 1920×1080 Asset-Zähler 4 → 5 → 6 → 7; ffprobe
  erkennt die 3.268-B-Fixture-Datei als 2,0 s / 320×180 / 30 fps; keine
  Konsolenfehler. Ein echter OS-Dateimanager-Drag wurde nicht geprüft.
- Grenzfälle: Clip-Drag −400 px → Start 0, Trim +400 px → 120 Frames,
  Trim −500 px → 1 Frame. Split mit Playhead exakt 0 → Clip-Mitte
  (30 + 30 Frames); ein Klick bei Frame 1 splittet dagegen 1 + 59. Die
  absichtliche Überlappung wird als Timeline-Issue gemeldet.
- Der erneute UI-Lauf nach den Storage-/Provider-Änderungen fand keinen
  UI-Defekt; die Studio-UI blieb dabei unverändert.
- Keine vollständige Klick-für-Klick-Regression; Dissolve, Undo/Redo und
  Recovery nach Absturz nicht erneut geprüft.

## Sichere Speicherbereinigung (05.12.2026)

- Nur Cache- und Testreste entfernt: eigener QA-Datenordner/Serverlog,
  `pytest-of-*` im System-Temp, `.pytest_cache`/`.ruff_cache` sowie der
  Pip-Paketcache (`pip cache purge`: **3.363 Dateien, 2.458,6 MB**).
- Keine Projektassets, Renders, Evidenz oder Release-Artefakte gelöscht;
  `dist/` blieb unverändert, alle drei SHA256-Prüfsummen OK. `node_modules`
  und `.venv` wurden bewusst nicht angetastet.
- Freier Speicher stieg von zeitweise **~557 MiB** auf **~2,9 GiB**
  (`df -Pm`: 2.936 MiB); die Systemplatte ist mit 99,4 % (UI; `df` rundet auf
  100 %) weiterhin fast voll. Ein größerer Projekt-Build-/Temp-Rest war lokal
  nicht vorhanden.
- Der historische QA-Server auf Port 8137 wurde beendet. Der aktuelle Live-Lauf nutzt 8080; seine Fixtures liegen unter `.tmp/qa_fixtures-8080` und wurden nicht erneut gelöscht.

## Storage & Provider (05.12.2026)

- **Storage-API:** `GET /api/studio/storage` liefert echte Laufwerkswerte,
  konfigurierte Pfade und Warnungen; PATCH persistiert Limits. Cleanup ist auf
  den app-eigenen Unterbaum `<root>/.faceless-studio/cache` oder ein explizit
  markiertes, vorher leeres externes Cache-Verzeichnis begrenzt; ein frei
  gewählter persönlicher Root und seine übrigen Dateien werden nie gelöscht.
  Ein markierter externer Cache verliert seine Löschbarkeit, sobald er durch
  einen Root-Wechsel unter den Root fällt; ein solcher Root-Wechsel wird
  verweigert. Tests: 18 Manager- und 8 API-Tests.
- **Render-/Upload-Preflight:** Bei zu wenig freiem Speicher antwortet die API
  mit HTTP 507 und einer kurzen Reserveempfehlung, bevor ein Render queued
  oder ein Upload mit `Content-Length` gestreamt wird. Uploads ohne Länge werden
  vor dem Streamen mit HTTP 411 abgelehnt; ein Body, der die deklarierte Länge
  überschreitet, wird während des Streamens mit HTTP 409 gestoppt. Nach einer
  Pfadänderung sind Upload
  und Render bis zum Neustart mit HTTP 409 gesperrt, damit nicht in den alten
  Pfad geschrieben wird. Tests mit virtuellem 100-MiB-Laufwerk und
  Chunked-Request.
- **Provider-Seite:** Storage & Performance bei 1280×720 im echten Server
  geprüft, keine Konsolenfehler, kein horizontaler Überlauf;
  `docs/mission/storage-settings-1280.png`.
- **Kilo Free live (anonym, ohne Key, laufende Studio-API):** `connect` HTTP
  200, `discover` HTTP 200 mit **16 ausschließlich kostenlosen, textausgebenden Modellen** aus
  einem Katalog von 468 (Preis-Metadaten prompt/completion 0, text-only).
  `kc/kilo-auto/free` wird vor dem Request auf `kilo-auto/free` normalisiert;
  direkt an den Gateway gesendet liefert der Alias **HTTP 401
  PAID_MODEL_AUTH_REQUIRED** und ist damit kein gültiger Gateway-Modellname.
- **Kilo Completion:** HTTP 200, Text `PONG`, aufgelöst auf
  `reflection/beam-contributor`, 91 Tokens, 1.408,5 ms Provider-Latenz.
- **Kilo Streaming:** HTTP 200 `text/event-stream`, im finalen Lauf
  **8 SSE-Ereignisse** (`start`, `meta`, 5× `delta`, `done`), Text `PONG`,
  `complete=true`, 85 Tokens, 944,7 ms. Die Delta-Anzahl ist variabel:
  beobachtet wurden 8, 9 und 12 Events bei gleichem Prompt; alle mit `done`.
- **Kilo Structured Output:** HTTP 200, `response_format=json_object`, geparst
  `{"status":"ok","provider":"kilo"}`, 127 Tokens, 1.094,8 ms.
- **Kilo Fehler/Gate:** anonyme Auswahl eines bezahlten Modells wird lokal mit
  HTTP 401 abgewiesen, bevor ein Request entsteht. Offizielles HTTP 402 heißt
  „Insufficient balance“ für bezahlte Modelle; der Free-Pfad liefert 200.
  Die Runtime läuft mit `free_only=true` und einem 0-EUR-Budget: automatische
  Ziele brauchen Preis-Metadaten 0 oder die dokumentierte ID
  `kilo-auto/free`; bekannte bezahlte Modelle werden auch bei expliziter
  Auswahl vor dem Request blockiert. Chat und Streaming fallen nie automatisch
  auf ein unbekanntes/bezahltes Modell zurück.
  Offizielle Grenze: 200 Requests/Stunde/IP; Prompts können protokolliert
  werden. Belege: `docs/mission/kilo-free-live-2026-12-05.json`,
  `docs/mission/kilo-free-ui-2026-12-05.json`.
- **Kilo UI-Harness:** `scripts/qa/provider_ui_check.py` startet einen echten
  1280×720-Viewport, prüft Inferenz/SSE/JSON und simuliert 402; Screenshots
  sind Full-Page (1280×2144/2191) und werden im Evidence-JSON von der
  Viewport-Angabe getrennt ausgewiesen.
- **Kilo UI (1280×720):** Inferenztest, Streaming-Test und JSON-Test erfolgreich;
  Provider-Badge wechselt auf „verfügbar · Free“; ein simulierter 402 zeigt
  „nicht verfügbar“ statt Erfolg. Screenshots:
  `docs/mission/kilo-free-provider-1280.png`,
  `docs/mission/kilo-free-unavailable-1280.png`.
- **NVIDIA:** lokaler Scheduler konservativ 40 RPM; der Live-403 ist damit
  nicht behoben und wird nicht als Provider-Erfolg gezählt.

## Clean-Archive-Build

Commit aus dem finalen `git archive`, entpackt ohne `.git`/Submodule,
Build-only-venv: `sha256sum -c` 3× OK. Exakte Größen/Hashes stehen in
`dist/BUILD_MANIFEST.json` und `SHA256SUMS.txt`. Clean-Portable-Smoke und
Clean-Setup-Zyklus wie oben, mit denselben Ergebnissen.

## Offen

- Interaktive Installer-Dialoge.
- Capture-Suite (7 Netzwerktests deselektiert).
- Capsule-Provider-Generierung (nur lokale Paketgenerierung belegt).
- Natives Edge-App-Fenster und echter Windows-Explorer-Drag.
- NVIDIA-Live-Key (403); 40 RPM ist lokal getestet, nicht beim Anbieter.
- Externe SSD/alternativer Windows-Datenträger für Storage-Pfade.

## Nachtrag 05.12.2026 — strikte Kostenpolicy und Modell-Fähigkeiten

Ausgeführt auf dem lokalen Arbeitsbaum, anonymes Kilo, isolierte Datenbank:

- **Policy:** Chat, Inferenztest, Streaming, Structured Output und
  Fähigkeiten-Probe laufen über `ProviderRuntime` und `providers/policy.py`.
  Unbekannte Preise sind ohne per Provider gespeicherten Opt-in gesperrt;
  bekannte Preise sind immer gesperrt; automatische Fallbacks nutzen nur
  `free`/`local`. Regressionen: `tests/providers/test_cost_policy.py`.
- **Live Kilo:** `connect` 200 anonym, `discover` 200 mit 16 Free-Modellen.
  `kilo-auto/free`: PONG, 91 Tokens, `usage.cost=0.0`, `cost_status=free`,
  1.409 ms; Stream 200 `text/event-stream`, 8 Ereignisse inklusive `done`
  und `cost=0`, 945 ms; JSON 200 `{"status":"ok","provider":"kilo"}`,
  127 Tokens, 1.095 ms. Beleg:
  `docs/mission/kilo-free-policy-live-2026-12-05.json`.
- **Tatsächliche Kosten:** Top-Level-`usage.cost` und
  `cost_details.upstream_inference_cost`/`total_cost` werden gemeinsam
  ausgewertet (Maximum); auch Top-Level 0 plus verschachtelte 0,01 USD wird
  erkannt. Ein positiver Wert wird als `observed_cost_usd` persistiert, das
  Modell als `paid` gesperrt und ein `cost_incident` protokolliert. Fehlt die
  Modellzeile, wird sie defensiv angelegt; die Laufzeitsperre greift sofort.
  Regressionen: `test_nested_cost_details...`,
  `test_cost_incident_is_persisted_when_the_model_row_is_missing`.
  `replace_models()` übernimmt `observed_cost_usd`/`observed_cost_at` aus der
  vorherigen Modellzeile; `test_actual_reported_cost...` prüft Discovery und
  einen neuen Service-/Runtime-Start danach. Das verhindert, dass ein
  Katalog-Refresh eine echte Kostenbeobachtung wieder als frei darstellt.
- **Fähigkeiten-Stichprobe (8/16):** 6× Text unterstützt, davon 5× auch JSON;
  `scaledown/toolcall:free` verlangt ein nichtleeres `tools`-Array und ist
  für normalen Chat/JSON ehrlich `unsupported` (JSON wurde separat getestet);
  `baidu/ernie-5.5-flash-preview:free` bekam in diesem Lauf 429 und ist
  `unverified`; `stealth/tinsel-alpha` Text OK, JSON endete bei
  `max_tokens=256` im Reasoning-Limit und ist `unverified`. Laufzeit 231,4 s.
  Beleg: `docs/mission/kilo-free-capability-sample-2026-12-05.json`.
- **UI 1280×720:** 16 Modelle, `Free` auf allen, Text/JSON/Stream-Status,
  `scaledown` sichtbar `nicht unterstützt`; `baidu` `ungetestet`,
  `tinsel` Text unterstützt/JSON ungetestet; Zusammenfassung inklusive
  `JSON unbestimmt: 2` und `Kostenpolicy gesperrt: 0`; keine Konsolen- oder
  Page-Errors. Full-Page-Beleg:
  `docs/mission/kilo-free-capabilities-1280.png`, Messwerte:
  `docs/mission/kilo-free-capabilities-ui-2026-12-05.json`.
- **Provider-UI-Harness:** `scripts/qa/provider_ui_check.py` Exit 0;
  Inferenz 1.004 ms/90 Tokens, Stream 92 Tokens, JSON 110 Tokens,
  simulierter 402 → `nicht verfügbar`; Full-Page-Maße 1280×2144 und
  1280×2191. `docs/mission/kilo-free-ui-2026-12-05.json`.
- **Regression:** `pytest tests -q` → **271 passed, 7 deselected** in 41,44 s;
  Ruff clean; Provider-Inline-JS `node --check`-äquivalent clean.
- **Nicht behauptet:** vollständige 16/16-Abdeckung, echte 402-Antwort,
  Tool-Calling-Test für `scaledown`, Streaming-Fähigkeit für ungetestete
  Modelle.
