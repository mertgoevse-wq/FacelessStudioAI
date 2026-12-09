# Next Checkpoint

**Aktueller Stand: der erste Abschnitt. Ältere Abschnitte sind historische Checkpoints; ihre Flow-, Stimmen- und Engine-Aussagen gelten nicht mehr.**

## GitHub-Shorts mit wiederkehrendem Host · 09.12.2026

Der Modus **GitHub with Sascha** nutzt das vorhandene Host-Motiv, eine feste deutsche Piper-Stimme und echte öffentliche GitHub-Metadaten. Der Tagesprompt überspringt Repositories mit abgeschlossenen Folgen in diesem Studio. Beim nächsten Checkpoint natürliche Gestik und eine phonembasierte Mundanimation in demselben Ausschnitt gegen das aktuelle Ergebnis prüfen. [Wiederkehrender Host und GitHub-Workflow](SASCHA_GITHUB_SHORTS.md)

## Sichtbare lokale Prompt-Produktion · 09.12.2026

Das Crew-Panel zeigt Rollen, Provider, Modell, Ergebnisse, MP4-Vorschau und
Untertitel aus dem lokalen Whisper. Die Browser-QA nutzte eine isolierte
Studio-Datenbank. Der separate Windows-Launcher öffnete das Edge-App-Fenster.
Der Live-Katalog von OmniRoute enthält 16.888 Einträge. Inferenz wartet auf einen
nachweisbaren Nullkostenschutz pro Upstream. Codex-Quotenstatus `UNKNOWN`.

**Nächster konkreter Schritt für Tech-Shorts:** Eigene UI-Demos als editierbare
Einstellungen in den Modus **Faceless tech short** aufnehmen. Die aktuelle
Fassung kann eigene animierte Grafik, Sprecherstimme, Klangbett und Wort-Highlights
aus einem Ein-Satz-Prompt produzieren. [Referenzanalyse](FACELESS_REFERENZ_2026-12-09.md)

**Weiter für fotorealistische Filme:** Einen erreichbaren ComfyUI-/Wan2GP-Rechner
mit kompatiblem Modell prüfen und zwei Einstellungen mit derselben
Motivreferenz durch den Studio-Workflow rendern. Die auf diesem Rechner
verfügbaren Pfade liefern eine prozedurale Miniatur oder illustrierte Bewegung.
Die drei gepinnten Open-Higgsfield-Workflows sind über Crew verfügbar.

[Projektanalyse, Filme und Nachweise](PROJEKTANALYSE_2026-12-09.md)

## Google Flow angemeldet · zwei echte Flow-Filme · 09.12.2026

**Status:** Der persistente Flow-Browser ist mit dem Google-Konto des Nutzers
angemeldet. Google verlangte einen Passkey und eine Telefonbestätigung; der
Nutzer bestätigte einmalig. Das Passwort wurde nicht eingegeben. Die Sitzung
liegt lokal in `data/flow-profile` und überlebt den Wechsel zu headless.

**Filme:** `showcase-flow-cup-2026-12-09.mp4` (720×1280, 8,04 s, 2.663.941 B,
SHA256 `992b7dd7…`, QC 5/5, −15,99 LUFS) und
`showcase-flow-noir-2026-12-09.mp4` (1280×720, 8,04 s, 4.260.974 B,
SHA256 `e3853574…`, QC 5/5, −16,11 LUFS). Beide: Flow Omni 1.2 Flash, 720p
nativ, 24 angezeigte Credits pro Clip, 48 insgesamt, kein Kauf. 1080p/4K sind
Upscales und wurden nicht geladen.

**Stimmen:** `piper:en_GB-alan-medium` (neu installiert), `voice_polish.py`
(Raumreflexion, EQ, Kompressor, Limiter, −16 LUFS). Tasse 7,651 s, Noir
5,376 s. Whisper hört im Mix und in der Einzelzeile „Faceless Studio though“;
ein menschlicher Hörtest fehlt.

**Tests:** `tests/studio/test_voice_polish.py` 3/3 passed (inkl. Narration-Anbindung); Ruff sauber. Die
volle Suite (448 passed, 7 deselected) lief vor den zwei neuen Tests.

**Verworfen:** Der lokale Code-Film-Noir lief mit ca. 17 s/Frame; nach sechs
Frames gestoppt. Flow lieferte den Noir-Clip in ca. einer Minute und in
höherer Qualität.

**Grenzen:** Kein menschlicher Seh-/Hörtest; 720p nativ; keine
Figuren-Kontinuität; Flow ist UI-Automation ohne API; Google kann eine neue
Telefonprüfung verlangen. Das im Chat genannte Google-Passwort sollte
geändert werden; es wurde nicht gespeichert.

**Belege:** `FLOW_SHOWCASE_2026-12-09.md`, beide
`showcase-flow-*.evidence.json`, `*.mp4.qc.json`, drei Flow-Screenshots und
zwei Kontaktblätter.

## Live-Crew-Werbespot und Flow-Browser · 09.12.2026 (vorheriger Checkpoint)

**Status:** Der Werbespot ist mit der echten Live-Crew neu gerendert und hat
die Preview ersetzt. Fünf Rollen liefen ohne Fixture-Flags: Writer,
Cinematographer und QA über NVIDIA NIM, Researcher über Pollinations, Sound
über Kilo; alle `cost_status=free`. Der Code-Film lief lokal in `standard`
(640×360, 20 spp), die Narration über `piper:de_DE-thorsten-medium`, das
Klangbett `felt-paper` bei −14 dB.

**Datei:** `artifacts/productions/faceless-studio-advert.mp4`, 9,833 s,
1280×720, 24 fps, H.264/AAC, 2.035.484 Bytes, SHA256
`fa053eca2866e3645062dbf97c4fc574b4c4ffebcef86f73ac0ef4088153c23e`,
QC 5/5, −16,0 LUFS, −3,03 dBTP. Die alte Preview (10,25 s, 480×270/8 spp,
`92ca955c…`) wurde ersetzt. Die neue Quelle hat 1,78× Pixel und 2,5× spp;
die Laplacian-Varianz stieg von 46,6 auf 70,13 (+50,5 %).

**Laufzeit:** Der Code-Film-Render brauchte 16:30 min für 240 Frames
(ca. 10–12 s/Frame); der FFmpeg-Schnitt 3,32 s. `final` (960×540, 48 spp)
wurde auf der Live-Szene mit ca. 75 s/Frame gemessen und nach zwei Frames
gestoppt; für 10 s Film wären es fast 4 h. `standard` ist der höchste
vertretbare Modus.

**Tests:** 448 passed, 7 deselected in 136,27 s; eine
Cache-Permission-Warnung, keine Fehler. Neu: 5 Flow-Browser-, 3 Sound-Bed-
und die Multilingual-Chatterbox-Tests.

**Google Flow (Stand vor dem Login):** Der headless Mini-Browser ist live: echte Seite geladen,
Screenshot, Mausklick, Stop und Download-Import getestet; 0 Page-Errors. Das
Profil war zu diesem Zeitpunkt nicht angemeldet. Seit dem Login am Abend gibt
es zwei echte Flow-Clips (Abschnitt oben). Belege: `flow-browser-2026-12-09.json` und zwei
Screenshots.

**Lokal hinterlegt:** `models/whisper-base` (142 MB, mehrsprachig) ist
installiert und hat den Werbespot transkribiert. Chatterbox Multilingual ist
vorbereitet, aber gegen 4,0 GB frei nicht installierbar (3,2 GB Gewichte plus
Python-3.12-Runtime). Wan2.1/CUDA ist ohne NVIDIA-GPU hardwareblockiert.

**Ehrliche Grenzen:** Kein menschlicher Seh-/Hörtest; nur vier Frames und ein
Whisper-Transkript. Die Filz-Szene interpretiert den Shotplan als Landschaft,
nicht als Schreibtisch und Hand. Whisper base hört im Mix „Faiselstudio“ und
„Fällen“; die Einzelzeile wurde als „Faceless Studio“ erkannt. Die Schreibweise
„Fäisläss“ ist eine TTS-Hilfe.

**Nächste Schritte (vollständig in `FILM_STACK_ROADMAP.md`):**
1. Wan2.1 1.3B auf einer CUDA-Maschine mit ≥8 GB VRAM und ≥20 GB frei.
2. Flow-Session bei Bedarf neu bestätigen; die zwei Clips sind geladen.
3. Chatterbox Multilingual installieren, sobald ≥7 GB frei sind.
4. `quality=auto` mit Frame-Budget und Per-Shot-Override.
5. Sidechain-Ducking und Loudness-Ziel im Render.
6. Menschlichen Seh-/Hörtest protokollieren.
7. Set-Kontinuität über mehrere Shots.

**Belege:** `artifacts/productions/faceless-studio-advert.evidence.json`,
`faceless-studio-advert.mp4.qc.json`, `faceless-studio-advert-contact-2026-12-09.png`,
`docs/mission/live-crew-advert-2026-12-09.json`,
`docs/mission/flow-browser-2026-12-09.json`,
`docs/mission/FILM_STACK_ROADMAP.md`.

## Automatischer Werbe-Testlauf · 08.12.2026 (ersetzt am 09.12.)

**Status:** Die Prompt-Produktion nutzt jetzt standardmäßig `auto`: zuerst ein
wirklich verfügbarer lokaler Wan2GP-MCP-Endpunkt, sonst Code film, sonst der
erste verfügbare lokale LTX-/Wan-Graph, sonst illustrierte Motion. Die fünf
Looks liegen nur noch in `scripts/studio/film_looks.json`; Python und Node
lesen dieselbe Datei, und die API lehnt unbekannte Look-Schlüssel ab. Der
Open-Generative-AI-Adapter spricht den MCP-v1-Handshake, pollt Jobs und lädt
Clips; ein lokaler Chatterbox-Adapter und ein OpenWhispr-Dictation-Endpunkt
mit Crew-Knopf sind eingebaut. Keiner davon lädt automatisch Gewichte oder
ruft eine bezahlte Cloud-Route auf.

**Deterministischer Beleg.** `tests/studio/test_production_fixture.py` fährt
den echten HTTP-Pfad mit `FACELESS_FIXTURE_CREW=1` und
`FACELESS_STUB_CODE_FILM=1`: fünf Crew-Rollen, Storyboard, MP4, Provenance,
Reload und ein erzwungener Fehlerpfad (`FACELESS_FIXTURE_FAIL=1`) ohne echte
Provider. `tests/studio/test_production_ui.py` bedient zusätzlich die echte
Crew-Ansicht im Browser, startet die Produktion und prüft die Provenance nach
einem Reload. Der manuelle Storyboard-Pfad liefert `provenance` für Code, LTX,
Wan und Open Generative AI; die alte Look-Liste im `Literal` ist entfernt.

**Rangfolge der nächsten Verbesserungen.**

1. **Echten lokalen Videocheckpoint ermöglichen** (Wan2.1 T2V 1.3B,
   Apache-2.0): braucht ≥20 GB frei und eine CUDA-GPU mit ≥8 GB VRAM; ohne das
   bleiben Code film und der vorhandene Wan2GP-Loopback die einzigen Pfade.
2. **Chatterbox-Nano-Stimme lokal installieren** (MIT, ca. 2,8 GB plus Torch,
   Python 3.11/3.12): würde die ElevenLabs-nächste Stimme liefern; die
   englische Basis bleibt für deutsche Skripte bewusst Piper.
3. **OpenWhispr-Dictation mit lokalem Whisper-Modell** aktivieren
   (`FACELESS_WHISPER_MODEL`), damit der Crew-Knopf ohne Cloud transkribiert.
4. **Code-Film-Standard/Final auf dieser GPU messen** und einen
   Qualitäts-/Zeit-Schwellenwert in die UI schreiben; Preview ist der einzige
   praxistaugliche Modus ohne dedizierte GPU.
5. **Narration-Puffer** ist umgesetzt: jeder Code-Film-Shot rendert 1,0 s
   Quell-Tail, sodass eine längere Stimme das Bild proportional strecken kann,
   statt den Lauf zu verwerfen. Ein Standard-/Final-Lauf mit Tail steht noch
   aus.
6. **Menschlichen Seh- und Hörtest** des Werbe-Testvideos dokumentieren;
   Messwerte und QC ersetzen kein Urteil.

**Werbe-Testvideo.** Der Lauf ist erfolgreich: 10,25 s, 1280×720, H.264/AAC,
2.042.424 Bytes, SHA256 `92ca955cf6fe0673560e0947d4e7a800af1885bd5067f1fdf8cc5bacc754ee4c`,
QC 5/5, Stimme `piper:de_DE-thorsten-medium`, Bild 252 → 246 Frames. Datei:
`artifacts/productions/faceless-studio-advert.mp4`; Beleg:
`faceless-studio-advert.evidence.json`. Es ist ein Preview-Lauf, kein
Higgsfield-Fotorealismus und kein menschlicher Seh-/Hörtest.

**Blocker.** Kein LTX-/Wan-Checkpoint, kein Chatterbox-Modell, kein lokales
Whisper-Modell; C: hat nur 1,9 GB frei und die Intel-Iris-Xe ist kein
CUDA-Gerät. Details und Installationsschritte stehen in
`HIGGSFIELD_STACK.md`.

## Lokaler Higgsfield-Filmstack · 08.12.2026

**Status:** Der Code-Film-Pfad ist live verifiziert; LTX-Video und Wan2.1 sind
als ComfyUI-Graphen und Statusprüfungen eingebaut, aber ohne lokale Gewichte.
Alle drei Pfade teilen die fünf Looks und den MCSLA-Compiler. Ein echter Lauf
über `scripts/qa/code_film_check.py` erzeugte ein 4,0-s-MP4 (640×360, H.264,
233.749 Bytes) in 108,2 s für 40 Frames bei 480×270/8 spp; der QC-Bericht ist
grün. Belege: `HIGGSFIELD_STACK.md`,
`code-film-live-2026-12-08.{json,mp4,png}`.

Die Crew-Ansicht bietet jetzt Code film, LTX-Video, Wan2.1, Look und
Render-Qualität; `/api/studio/film/engines` nennt für LTX/Wan den konkret
fehlenden Checkpoint. ComfyUI 0.47.0 läuft auf `127.0.0.1:8199`, hat die
Video-Nodes, aber nur den SD-1.5-Checkpoint; UNET- und CLIP-Listen sind leer.
Die Unslop-Prüfung fiel von 13 auf 1 Befund (echte Upload-Animation mit
Reduced-Motion-Fallback). Vollständige Suite: **439 passed, 7 deselected**;
darunter Film-Stack-, Fixture-HTTP-, Browser- und optionale-Engine-Tests sowie
ein Regressionstest, der einen zweiten Start nach Lease-Ablauf ablehnt,
solange der erste Worker-Thread lebt. Auf GitHub ist `master` committet und
gepusht (`c1004d4`); das Werbe-MP4 liegt als bewusste Ausnahme von der
MP4-Ignore-Regel im Repository.

**Nächster konkreter Schritt.** Zuerst Speicher und GPU prüfen und
entscheiden, ob ein LTX- oder Wan-Checkpoint lokal Platz hat. Nur dann ein
Modell in die ComfyUI-Ordner legen und einen einzelnen Shot über
`/api/studio/film/engines` → Generate live messen. Ohne diesen Platz bleibt
der Code-Film der einzige ausführbare Video-Pfad. Danach eine echte
Crew-Produktion mit Code film und manueller Sichtprüfung von mindestens zwei
Shots; bisher gibt es kein menschliches Seh- oder Hörurteil.

**Grenzen.** Kein fotorealistisches Higgsfield-Ergebnis auf dieser Hardware,
keine Modellgewichte gebündelt; der Push ist erfolgt. Die alten 8080-Server-
und Narration-Checkpoints bleiben unverändert.

## Neurale lokale Sprecherstimme · 08.12.2026

Die Narration nutzt jetzt standardmäßig eine lokale neurale Piper-Stimme;
Windows SAPI bleibt der Fallback, wenn keine Stimme oder kein Paket installiert
ist. Damit klingt die Sprecherspur nicht mehr wie die alte SAPI-Bibliothek,
sondern wie ein neuronales Stimmmodell, und sie sitzt auf Broadcast-Pegel.

- `scripts/studio/voice.py`: Discovery unter `models/voice` bzw.
  `FACELESS_VOICE_DIR`, Katalog mit Qualitätsrang (Medium, High, Emotional,
  Eva; Englisch Lessac), satzweise Synthese mit Pausen an Satzzeichen und
  Absätzen, leichte Tempo-Variation, zweipassiges EBU-R128-Mastering auf
  ca. −16 LUFS (Ziel ±0,5)/48 kHz. Ein Engine-Absturz wird als `VoiceError`
  übersetzt; gefrorene Builds lesen `models/voice` neben der EXE.
- `scripts/studio/narration.py`: Engine-Routing (`piper:`/`sapi:`),
  Spracherkennung, eine gemeinsame SAPI-Voice-Wahl für Default und Fallback,
  Bereinigung von Labels/Timecodes vor der Sprechertext-Ausgabe, derselbe
  Mastering-Pfad für beide Engines.
- `voice_setup`/`requirements-voice.txt`: Modelle inklusive
  `de_DE-thorsten-high` und `en_US-ljspeech-high` sind installiert (461 MiB,
  git-ignoriert); freier Platz auf C: 2,5 GB. Englisch nutzt die
  gemeinfreie LJSpeech-Stimme.
- UI: Voice-Liste mit Engine-Kennzeichnung, „Automatic“ bleibt vorausgewählt
  und überlässt die Sprachwahl dem Server, Statuszeile nennt die Engine.
- **Echter manueller Lauf:** Projekt `proj_b2e1932ef1cb`, derselbe deutsche
  Text, `piper:de_DE-thorsten-medium` über den normalen Crew-Button. Take
  14,734 s/48 kHz/−16,10 LUFS; Bild 433 → 442 Frames; Render
  `render_aca9d45a8a` (1080×1920, H.264/AAC, −16,10 LUFS), im Monitor
  unmuted bis zum Ende abgespielt.
- **Ein-Prompt-Produktion:** Projekt `proj_3347ca591275` mit Briefing,
  `image_style=cards`, Narration an. 5/5 Crew-Rollen, fünf Storyboard-Karten,
  neuronale Narration automatisch, Bild 420 → 393 Frames, Render
  `render_c1a7d671cb` (13,100 s, 1080×1920, −16,21 LUFS). Der erste Lauf
  sprach einen Timecode, weil die Label-Bereinigung vor der
  Timecode-Bereinigung lief; nach dem Fix wurde der Take neu erzeugt
  (`asset_6c491118ad5c`) und neu gerendert. `render_4c590afd05` bleibt als
  defekter Vergleich liegen.
- **Grenzen:** Kein menschlicher Hörtest in diesem Lauf; die Belege sind
  Messwerte und die erfolgreiche Wiedergabe des manuellen Films. High- und
  englische Stimme wurden synthetisiert und gemessen, aber nicht gehört;
  für Englisch ist die gemeinfreie LJSpeech-Stimme im Einsatz. Das
  Ein-Prompt-Video lief im nativen Browsertab nicht sauber bis `ended` (Tab
  wurde geschlossen); die manuelle Wiedergabe oben ist der Wiedergabebeleg.
  Das −16-LUFS-Ziel wird wegen der −1,5-dBTP-Grenze auf ±0,5 LU erreicht.
  `piper-tts` ist GPL-3.0 und bewusst optional.
- **Lizenzhinweis:** Die Thorsten-Gewichte sind aus der englischen
  Lessac-Stimme feinabgestimmt (Blizzard 2013, nur Forschung); die Modelle
  werden lokal geladen, nicht mitgeliefert. Vor einer Weitergabe ist eine
  Lizenzprüfung nötig, oder Eva (von Grund auf trainiert) wird der Default.
- **Nächster Schritt:** Fünf Stimmen mit einem echten Hörurteil vergleichen
  (Medium/High/Emotional/Eva/LJSpeech) und danach entscheiden, ob High der
  Default wird.

## ComfyUI für Agenten und Produktion · 07.12.2026

ComfyUI ist jetzt ein vollständiger lokaler Bildpfad im Studio, nicht nur eine
Checkpoint-Abfrage. Der Client spricht ausschließlich Loopback-HTTP an, listet
installierte Checkpoints, startet die installierte Comfy Desktop auf expliziten
Klick, nimmt Bilder als Hintergrundjob an, pollt Queue und Historie und importiert
das Ergebnis in die Mediathek. Ein fester Graph aus Standardknoten wird serverseitig
gebaut; eigene Workflows, API-Nodes und Client-Graphen werden nie angenommen.

- Routen: `GET /api/studio/comfy/status`, `GET /api/studio/comfy/checkpoints`,
  `POST /api/studio/comfy/launch`, `POST /api/studio/comfy/jobs`,
  `GET /api/studio/comfy/jobs/{id}`, `POST /api/studio/comfy/image`.
- Agenten: `studio.comfy_status`, `studio.comfy_image` und
  `studio.comfy_storyboard` erscheinen im Control-Katalog und in der MCP-Bridge.
- Produktion: `studio.produce_video` akzeptiert `image_style=comfy` sowie
  Checkpoint, Schritte und Animation; der Storyboard-Schritt erzeugt ein Bild
  pro Shot, animiert es optional mit FFmpeg und platziert es auf einer leeren
  Timeline. Bei einem Fehler werden importierte Assets aufgeräumt.
- UI: Crew-Panel mit Status-Badge, Checkpoint, Schritten, Prüfen/Starten und
  einem Testbild aus dem Briefing; Storyboard-Stil „ComfyUI images (local model)“
  und Visuals-Auswahl in der automatischen Produktion. Auf CPU-Geräten setzt
  das Panel die Schritte einmalig auf 8 und wählt einen einzelnen Checkpoint
  automatisch; eine bewusste Änderung durch den Nutzer bleibt erhalten.

### Echte Läufe

Ein isoliertes ComfyUI 0.47.0 lag unter `.tmp/comfy-rig` (eigener Checkout,
Python 3.14.7, Torch 2.15.0+cpu) auf `127.0.0.1:8199`. Verwendet wurde
`v1-5-pruned-emaonly-fp16.safetensors` (2,0 GB, Metadaten: Stable Diffusion 1.5,
CreativeML Open RAIL-M). Das Studio lief isoliert auf `127.0.0.1:8140` mit
`FACELESS_COMFY_URL=http://127.0.0.1:8199`.

- Einzelbild über die Studio-Jobroute: 512×512, 8 Schritte, **187,52 s**,
  319.906 Bytes; gespeicherte Pixel 512×512. [Nachweis](comfyui-live-2026-12-07.json)
- **Projektmaß-Regression:** Ein Projekt mit 1080×1920 sendet seine Maße an die
  Jobroute; der Server klemmt sie auf **432×768**, führt den Job aus und meldet
  dieselben Maße für Job und gespeichertes Asset. 8 Schritte, **240,97 s**,
  412.809 Bytes. [Nachweis](comfyui-live-canvas-2026-12-07.json)
- **Comfy-Panel, 1080×1920:** 8 Schritte, **305,79 s**, Asset 427.593 Bytes;
  danach 1 Schritt, **64,68 s**, Asset 424.957 Bytes. Beide Jobs liefen über den
  Seiten-Handler; nach dem Fix meldet das Panel „Image imported“, aktiviert
  Generate wieder und lädt die Mediathek neu. [Nachweis](comfyui-ui-canvas-2026-12-07.json)
- Agentenwerkzeug `studio.comfy_image`: 512×512, 6 Schritte, Event meldet
  **155,9 s**, Asset `asset_a97f937057b3` (425.897 Bytes).
- Agentenwerkzeug `studio.comfy_storyboard`: 2 Shots, 432×768, 6 Schritte,
  **301,94 s**, 2 PNGs und 2 animierte MP4-Clips, 210 Frames auf der Timeline.
- FFmpeg-Render: **1080×1920, 30 fps, 7,0 s, 2 Clips, H.264, 1.158.107 Bytes**,
  SHA-256 `9a428179…651983e`; zwei extrahierte Frames zeigen echte ComfyUI-Bilder.
  [Storyboard-, Agenten- und Render-Nachweis](comfyui-storyboard-render-2026-12-07.json)
- ComfyUI führte fünf Prompts aus; das Serverlog meldet 188,57/182,85/150,72/
  151,52/138,57 s. Der Lauf war CPU-only.

**Vollständige Produktion mit Skript, Crew, ComfyUI, Narration und Render:**
Projekt `proj_20c43df737e6`, 1080×1920, 30 fps, Skriptmodus. Fünf Rollen liefen
über den anonymen Kilo-Free-Gateway (`kilo-auto/free`, Kosten 0): Writer,
Researcher, Cinematographer, Sound und QA. Der ComfyUI-Storyboard-Schritt
erzeugte **5 Bilder à 432×768** (2 Schritte), animierte sie zu 2–4-s-Clips und
platzierte sie; SAPI erzeugte **5,6029 s Narration** aus dem gelieferten Skript.
Die Timeline ist **420 Frames / 14,0 s** lang, die Narration passt hinein. Der
Render ist **1080×1920, 30 fps, H.264 + AAC, 14,0 s, 1.941.393 Bytes**,
SHA-256 `c07ef748…9432e584`; `ffprobe` bestätigt beide Streams.
[Vollproduktions-Nachweis](comfyui-full-production-2026-12-07.json)

Ein erster Versuch über Pollinations `openai-fast` brach mit **HTTP 402
ProviderPaymentRequiredError** ab; die dokumentierte anonyme Free-Route war zum
Laufzeitpunkt nicht verlässlich kostenlos. Der Lauf wurde nicht mit einem
Bezahlschlüssel wiederholt. Kilo Free antwortete im Probe mit `OK`, Kosten 0,0
und 24,469 s. Die Crew-Texte des kleinen Writer-Modells enthielten defekte
UTF-8-Satzzeichen; das ist ein Qualitätsmangel, kein echter Providerfehler.

### Tests und Browser

`tests/studio/test_comfy.py` enthält **25 Tests** für Status, Queue, Jobphasen,
Checkpoint-Grenzen, Projektmaß-Klemmung, Job-Cap, Launch-Port, Import, Fehler,
Storyboard-Aufräumen und die Projekt-Sperre. Die volle Suite meldete
**379 passed, 7 deselected in 95,70 s**; Ruff meldete „All checks passed“.
Das getrackte Werkzeug `scripts/qa/comfy_check.py` wiederholt den echten
Bildlauf mit den Projektmaßen und schreibt Version, Gerät, Checkpoint, Dauer
und Pixelgröße als JSON.

Im isolierten Browser zeigte das Crew-Panel `ONLINE` mit ComfyUI 0.47.0 und cpu,
wählte den einzigen Checkpoint automatisch, setzte die Schritte auf 8 und
aktivierte „Generate image from brief“. Der Storyboard-Knopf war nach dem
Platzieren der Clips deaktiviert und erklärte, dass eine leere Timeline nötig ist.
Es gab keine Konsolenmeldungen oder Seitenfehler. Physische Pointer- und
Tastatureingaben erreichten die Vorschau in dieser Sitzung nicht; die
Zustandswechsel wurden über dieselben Seiten-Handler ausgelöst, die ein Klick
verwendet.

Zwei Audit-Fixes wurden dabei live gefunden und behoben: Der Job-Poll blieb nach
Abschluss auf „rendering“ stehen, weil die GET-Antwort aus dem Browser-Cache
kam; alle `/api/`-Antworten tragen jetzt `Cache-Control: no-store`. Außerdem
akzeptiert die Jobroute die Projektmaße bis 7680×4320 und führt den Job auf dem
latentenkompatiblen 8er-Raster aus; Job und Asset melden dieselben Maße.
Ein dritter Fix begrenzt gleichzeitige Studio-Jobs auf vier, verhindert
parallele Storyboards pro Projekt und verweigert den Desktop-Start bei einem
benutzerdefinierten Port.

### Grenzen

- Comfy Desktop 1.2.4 ist installiert, wurde aber nie durch den Erststart-Assistenten
eingerichtet. Der echte Lauf nutzt deshalb den separaten `.tmp`-Checkout; die
Desktop-Exe wird nur auf ausdrücklichen Klick gestartet.
- CPU-Inferenz ist langsam (ca. 60–300 s pro 432×768-Bild, je nach Schritten und
  Last). SD 1.5 bei 1–2 Schritten liefert grobe Kompositionen; das ist ein echter
  Modelllauf, keine Qualitätszusage.
- Es entstehen Stillbilder mit lokaler Kamerafahrt, kein KI-Video. Ein AI-Video-
  Modell ist nicht angebunden.
- Pollinations `openai-fast` antwortete live mit HTTP 402. Die dokumentierte
  anonyme Free-Route ist damit nicht verlässlich; der Komplettlauf nutzt Kilo
  Free. Ein Ausweichen auf Bezahlschlüssel findet nicht statt.
- Projektmaße über 768 px längster Kante werden für ComfyUI auf ein
  8er-Raster mit maximal 768 px geklemmt; das fertige Video wird beim Render auf
  die Projektmaße skaliert.
- Ein gerade geschnittenes Storyboard wird beim Platzieren der SAPI-Narration
  proportional auf die Sprachdauer umgerechnet; jeder Shot behält Reihenfolge und
  relativen Anteil. Handbearbeitete Bilder mit Lücken, Übergängen oder gestapelten
  Videospuren behalten ihre Schnitte, dann wird die Sprache wie bisher gekürzt.
  Ein echter Lauf ist belegt: Die Produktion `0d8b34ce…` wurde über
  „Produce video“ im Studio gestartet (Projekt `proj_b2e1932ef1cb`, 1080×1920,
  Kilo-Free-Crew, fünf ComfyUI-Bilder à 4 Schritten, Skriptmodus). Die SAPI-
  Narration ist 552 Frames/18,4 s lang; das Bild wurde von 1260 auf 552 Frames
  umgerechnet. Der Render ist 1080×1920 H.264+AAC mit 552 Frames/18,4 s; Bild-
  und Tonspur enden beide bei 18,4 s. [Beleg](comfyui-narration-fit-2026-12-08.json)

**Nächster Schritt:** Der Shot-Parser liest Bereichsangaben wie „0.0–2.0s“ jetzt
als Spanne; die Live-Planung ergibt damit 540 statt 1260 Frames (Regressionstest
`test_seconds_ranges_use_their_span_not_the_range_end`). Der vorhandene Render
entstand noch mit dem alten Parser und bleibt deshalb in seiner Shot-Taktung
gestaucht. Mit dem Fix einen zweiten echten UI-Lauf produzieren und danach die
Crew-Qualität mit einem stärkeren freien Writer-Modell vergleichen.

Verwendete Repositories/Modelle:
[ComfyUI](https://github.com/Comfy-Org/ComfyUI),
[SD-1.5-Archiv](https://huggingface.co/Comfy-Org/stable-diffusion-v1-5-archive),
[CreativeML-Open-RAIL-M-Lizenz](https://huggingface.co/spaces/CompVis/stable-diffusion-license).

## ComfyUI: lokales Bild · 07.12.2026 — überholt

> Überholt durch den Abschnitt „ComfyUI für Agenten und Produktion“: Es gibt
> inzwischen echte Modellläufe, Agentenwerkzeuge, Storyboard-Platzierung und
> einen Render. Der folgende Text beschreibt den früheren Zwischenstand.

Der Crew-Bereich kann Checkpoints eines lokalen ComfyUI auf Port 8188 abrufen
und ein 512×512-Bild mit einem festen Workflow aus Standardknoten erzeugen. Das
Bild wird als Quelle in die Mediathek importiert. Nur der lokale Server wird
angesprochen; keine API-Nodes oder beliebigen Workflows werden eingereicht.

Fixture: simulierter ComfyUI-Server prüfte Liste, Queue, Ergebnis und Import.
Browser: **Find models** zeigte die tatsächliche Offline-Meldung. Ein echter
Server war nicht erreichbar, daher keine echte Generierung oder Qualitätsmessung.
Der Laptop meldete Intel Iris Xe, ca. 16,8 GB RAM und 31 GB freien Speicher.

**Nächster Schritt:** ComfyUI und kompatiblen frei nutzbaren Checkpoint mit
belegter Modelllizenz auf dem Laptop bereitstellen, dann einen echten Bildlauf
und Import messen; danach Bilder für mehrere Shots in den automatischen
Storyboard-/Renderpfad integrieren. Videoerzeugung ist noch nicht angebunden.

## Skript als Ausgangspunkt · 07.12.2026

Im Crew-Bereich wählt **Treat input as narration script** für **Produce video**
den Skriptmodus. Der Eingangstext wird an den lokalen Narrator weitergegeben;
die parallel arbeitende Crew plant Bild und Ton dazu. Der Studio-Control-Aufruf
`studio.produce_video` unterstützt ebenfalls `input_mode: script`. Bei der
Sprachaufbereitung können Regie-Labels und Timecodes entfernt werden.

Der HTTP-Fixture-Test prüft den Skriptfluss bis zur Narrator-Schnittstelle;
die Stimme war dabei simuliert. Im isolierten Browser wurden Auswahl und
Startknopf geprüft; ohne Provider zeigte Studio die erwartete Fehlermeldung.
Kein Live-Provider-Lauf und kein realer Sprach- oder Flow-Export für dieses
Feature. Bildmaterial bleibt lokal illustrierte Bewegung, keine Flow-Generierung.

**Nächster Schritt:** SAPI-Dauer vor der Bildmontage messen und Aufnahmen
passend anordnen; mit echtem Audio und exportiertem MP4 testen. Google Flow
bleibt manuell assistiert; die dokumentierte Veo-API ist ein separater Google-Cloud-
Dienst und ersetzt keinen Nachweis für Flow-Abokontingente oder kostenlose Nutzung.

## Qualitätskontrolle für automatische Sprechertexte · 07.12.2026

Der Ein-Prompt-Lauf stoppt vor dem Rendern, wenn die lokale Narration länger
als die Bildsequenz ist. Timeline und Sprecheraufnahme bleiben erhalten; die
Fehlermeldung empfiehlt, Bilddauer zu verlängern oder Text zu kürzen und manuell
zu rendern. Unit-Test und API-Fixture prüfen Fehlerstatus, Framezahl und erhaltene
Timeline. Der Crew-Bereich wurde im isolierten Browser geöffnet; der konkrete
Fehlerzustand wurde nicht im Browser durchgespielt.

**Nächster Schritt:** Bilddauer und Sprechertext automatisch aufeinander abstimmen,
ohne Sprache abzuschneiden oder bestehende Schnitte ungewollt zu verändern; danach
mit echtem SAPI-Audio, Browser und MP4-Wiedergabe überprüfen. Die unten aufgeführten
Aufgaben ComfyUI, ElevenLabs und Google Flow bleiben offen.

## Voice, Vorlagen und nächste Integration · 07.12.2026

Der Narrator zeigt installierte Windows-SAPI-Stimmen und ein einstellbares Tempo.
Chromium wählte Microsoft Hedda, erzeugte mit Tempo 140 ein Audio-Asset und
platzierte 80 Frames; das animierte Vorlagenbild lud. Die vollständige
Testsuite meldete 341 bestanden und 7 abgewählt. [Browsernachweis](voice-qa-2026-12-07.json).
Zwei eigene Vorlagen sind von einem verlinkten offenen Prompt-Repository inspiriert;
die GIFs sind illustrative Beispiele, keine garantierten Resultate.
ElevenLabs wurde recherchiert, eine Anbindung oder ein echter Account-Test fehlt.

**Nächste Schritte:** ComfyUI auf dem Laptop installieren oder vorhandene Instanz
ermitteln; `127.0.0.1:8188` war nicht erreichbar. Lokale Workflows ohne kostenpflichtige
Partner-Nodes und Modellverfügbarkeit prüfen, einen sicheren Render- und Importpfad
in Studio implementieren und mit echtem Lauf belegen. Die ChatGPT-Verbindung bietet
bisher keine nachgewiesene direkte Codebearbeitung; vorhandene MCP-Fähigkeiten und
authentifizierten Zugriff prüfen, bevor solche Rechte angeboten werden. ElevenLabs
nur mit geprüftem kostenlosen Kontingent integrieren. Google Flow bleibt ein
assistierter Übergabe-/Importablauf, keine vollautomatische Generierung.

## Ein-Prompt-Export, Google Flow und Modellkataloge · 07.12.2026

**Live Cinema → Crew → Produce video** gilt für eine leere Timeline.
Fünf Rollen planen parallel, Studio importiert animierte Einstellungen,
platziert optional SAPI-Sprechertext und rendert. „Blue hour“ lief über
NVIDIA NIM, Kilo und Pollinations und ergab **8 s H.264 mit Audio**. Abruf,
Download und Reload wurden im Browser geprüft. Die lokale Steuerung
bietet den gleichen Ablauf als `studio.produce_video` und
`studio.production_status`.
[Ein-Prompt-Nachweis](one-prompt-live-2026-12-07.json)

Der Lauf „Paper leaves“ mit der ausdrücklich gewählten ChatGPT-Option
setzte GPT-6.2-Sol als Writer ein und nutzte NVIDIA NIM und Kilo für die
anderen Rollen. Resultat **8 s, drei Clips einschließlich Sprecherstimme**.
Ein vorheriger Lauf mit nur zwei freien Routen brach beim Sound ab. Die
Rollenwahl kann jetzt bei Bedarf ein weiteres kostenloses Modell desselben
Providers versuchen.
[Plan-Crew-Nachweis](chatgpt-writer-live-2026-12-07.json)

**Google Flow wurde im angemeldeten Chrome-Fenster bedient.** Omni 1.2
Flash erzeugte einen vertikalen Clip bei 720p. Die Oberfläche zeigte vor
dem Einreichen **9 Guthabenpunkte** für eine Variante mit 3 Sekunden an.
Der Download maß **3,029333 s, 720 × 1280, 24 fps, H.264 mit Audio**. Der
Studio-Import stimmte per SHA-256 mit der Quelldatei überein. Studio
renderte **3,000 s** und spielte das Ergebnis im Monitor ab. Der
Shot-Handoff aus der Crew bereitet Einzelprompts vor. Generierung und
Download laufen in der Flow-Oberfläche.
[Messnachweis](flow-roundtrip-2026-12-07.json) ·
[Studio-Export](flow-lantern-studio-2026-12-07.mp4)

**Kataloge und Konto.** Im verbundenen Profil wurden Groq, NVIDIA NIM,
OmniRoute, Pollinations und UnoRouter aktualisiert. OmniRoute meldete
**16.732** sichtbare Modelle in 72 Präfixgruppen, darunter **11 Antigravity**.
Die Kataloganzeige bleibt von der Inferenzfreigabe getrennt. ChatGPT
meldete **8** Modelle. GPT-6.2-Sol beantwortete den UI-Test über den
verknüpften Plan mit PONG in **1.353 ms**, gemeldet wurden **20 Tokens**.
[Katalognachweis](connected-catalogs-2026-12-07.json) ·
[Kontonachweis](studio-account-flow-2026-12-07.json) ·
[OpenAI Responses API für Plan-Nutzung](https://developers.openai.com/siwc/token-sharing-open-source/models-and-inference)

Der aktuelle Quellruntime wurde auf `http://127.0.0.1:8081/studio/` mit
dem verbundenen Studio-Profil geprüft. **340 Tests bestanden, 7 abgewählt**.
Ruff und JavaScript-Syntaxprüfungen liefen ohne Fehler.

**Nächster Schritt.** Den Import eines Flow-Clips aus dem Shot-Handoff
direkt mit einem ausgewählten Timeline-Clip verknüpfen und konsistente
Figuren mit einem zweiten Shot im selben Flow-Projekt verifizieren.
OmniRoute-Inferenz kann ergänzt werden, sobald ein konkreter, durchgängig
kostenloser Upstream mit belastbarem Nachweis konfiguriert ist.

## Sprechertext, SAPI-Narration und MCP-Modell-Turn · 06.12.2026

Ein abgeschlossener Draft zeigt seinen Writer-Voiceover als **editierbaren
Sprechertext**. Die Oberfläche synthetisiert ihn lokal über **Windows SAPI**
(pyttsx3), übernimmt die WAV über den normalen Medienimport und legt sie auf
einer freien Tonspur bei Frame 0 ab. Die Platzierung wird auf die gerenderte
Sequenzlänge begrenzt; Bildclips, Schnitte und Laufzeit bleiben unverändert.
Ein Undo entfernt den ganzen Vorgang, ein Redo stellt ihn wieder her; eine
neue Aufnahme ersetzt **alle bisherigen Takes dieses Drafts** in einem
Snapshot, auch nach einem Undo und bei einem geteilten Clip. Der
Narrator-Bereich gleicht Notiz und Button nach Undo/Redo mit der Timeline ab.
Neue Takes tragen einen UTC-Zeitstempel im Asset-Namen, damit die Mediathek
mehrere Aufnahmen unterscheiden kann.
[Browsernachweis](narration-flow-2026-12-06.json) ·
[Studio-Ansicht](narration-flow-2026-12-06.png) ·
[Layout 3 Viewports](narration-layout-2026-12-06.json) ·
[Undo/Redo-Abgleich](narration-ui-reconcile-2026-12-06.json)

Der finale Lauf nutzte das neue Bäckerei-Briefing
`proj_59fbff6516e6` / Draft `d0b3acb32d1f4ba7a7bc3c1e45a41c26`. Der
Default-Text wurde im Browser bearbeitet, SAPI erzeugte 6,632 s PCM-Audio,
der Clip liegt mit 198 Frames auf der Tonspur. Die vier Bildkarten blieben
bei 450 Frames / 15 s. Der Render ist 15 s H.264 + AAC; der Programmmonitor
spielte ihn mit fortlaufender Zeit und dekodiertem Audio. Keine Console- oder
Page-Errors. Der Narrator-Bereich bestand zusätzlich bei 1280×720,
1366×768 und 1920×1080.

**MCP-Modell-Turn:** Die Stdio-Bridge meldet 12 Werkzeuge. Ein echter,
angepinnter Turn über NVIDIA NIM (DPAPI-Schlüssel) antwortete **PONG** in
1,77 s mit `cost_status=free`. Der ausgeschriebene Default von **512**
Tokens wurde ohne eigene `max_tokens`-Angabe erneut live geprüft: PONG in
2,99 s, ebenfalls frei. Ein nicht angepinnter Lauf ging an anonymes
Pollinations und zählt nicht als authentifiziert. Eine
ChatGPT/Codex-autorisierte Sitzung wurde nicht behauptet, weil dafür keine
echte Nutzerfreigabe vorliegt. [MCP-Beleg](narration-mcp-2026-12-06.json) ·
[Default-Turn](narration-mcp-default-2026-12-06.json)

**MCP-Narration:** `studio_narrate_draft` wurde auf einem zweiten Projekt
mit vier Bildclips über Stdio ausgeführt: Take A, Take B, Undo, Take C.
Nach C lag genau ein Audioclip auf der Tonspur; die vier Bildclips und
450 Frames blieben unverändert. Ein 74-Wörter-Take war als Asset 33,30 s
lang und wurde live auf **450 Frames** gekürzt (549 Frames entfernt). Die
Bridge wartet für Narration bis zu 300 s. [MCP-Narration](narration-mcp-receipt-2026-12-06.json) ·
[Live-Trim](narration-trim-live-2026-12-06.json)

**Audit-Fix:** Der erste unabhängige Audit reproduzierte zwei Stimmen nach
Undo und erneuter Ausgabe. Die Takes werden jetzt über ihre Narration-Assets
dem Draft zugeordnet und alle im selben Snapshot entfernt; ein geteilter
Take wird vollständig ersetzt. Der Narrator-Bereich zeigt nach Undo
„nicht auf der Timeline“ und bietet wieder **Generate** an, nach Redo wieder
**Replace**. Wird ein älterer Take wiederhergestellt, meldet er „An earlier
take is on the timeline…“ und lässt **Replace** aktiv; `narration.clip_id`
ist dann `null`. Der Project-Event-Stream läuft jetzt auch in Professional:
Eine externe MCP-Narration erschien ohne Reload. Eine externe Undo-Aktion
(`editor`) lädt bewusst nicht neu; die Studio-eigene Undo/Redo-Schaltfläche
tut es.

**Tests:** 337 bestanden, 7 abgewählt; Ruff und alle drei JavaScript-Syntaxprüfungen
clean. Feature-Commit `0dc8363`, Audit-Fixes `644bdc7`, `6a25095` und
`b24dc78`; dieser
Doku-Checkpoint folgt direkt darauf. Der laufende Server auf 127.0.0.1:8080
(PID 14792) bedient den Stand mit Timeline-Revision 11. Der erneute Render
`render_2c7b76611d` ist 391.651 Bytes groß und byte-identisch zum früheren
15-s-Render (gleicher SHA256).
Die offizielle Codex-Kontingentabfrage war in dieser Sitzung nicht verfügbar;
`CURRENT_STATE.json` führt sie als **UNKNOWN** mit dem letzten bekannten Wert.

**Konkreter Folgeauftrag.** Die Narration mit den Offline-Motion-Shots und
einem lokal erzeugten Ambient-Bett kombinieren, Loudness messen und eine
Ducking-Spur ergänzen. Für die nächste Ausbaustufe die Take-Texte als eigene
Datensätze führen, damit ein per Undo wiederhergestellter Take seinen eigenen
Text im Panel zeigt. Danach die Sprachaufnahme im gepackten Windows-Build
prüfen. Für einen ChatGPT/Codex-autorisierten Turn zuerst die echte
Nutzerfreigabe einholen; keine Zugangsdaten aus dem Vault übernehmen.

## Übergabe für Freebuff oder Claude Code · 06.12.2026

Der Stand enthält **Offline illustrations**, **Offline motion preview** und
eine projektgebundene MCP-Verbindung. Claude Code meldete die Verbindung als
erreichbar. Codex App Server erkannte zehn Werkzeuge. Ein lokaler Stdio-
Client verwendete einen gespeicherten Draft und renderte zwei animierte
Einstellungen über MCP. Ein separater Live-Draft lief über NVIDIA NIM,
Pollinations und Kilo. Sein lokaler Export ist 8 Sekunden lang.
[MP4](crew-offline-demo-2026-12-06.mp4) ·
[Live-Crew](crew-motion-live-2026-12-06.json) ·
[MCP-Erkennung](crew-mcp-2026-12-06.json) ·
[MCP-Render](crew-mcp-motion-2026-12-06.json) ·
[Verbindungsanleitung](STUDIO_CONTROL.md)

325 Tests bestanden, 7 abgewählt. Ruff und die JavaScript-Syntaxprüfungen
waren sauber. Die offizielle Statusabfrage meldete **8 %** im
300-Minuten-Fenster und **52 %** im Wochenfenster. Die Feature-Arbeit
endete an dieser Grenze.

**Konkreter Folgeauftrag.** Aus einem fertigen Draft editierbaren Sprechertext
anzeigen und mit der vorhandenen Windows-SAPI-Narration aus
`scripts/production/render.py` als lokale Audiodatei erzeugen. Das Audio
über den bestehenden Medienimport übernehmen. Die Platzierung auf der
Tonspur soll Laufzeit und Bildschnitt erhalten und sich rückgängig machen
lassen. Mit einem neuen Briefing Sprache per `ffprobe` sowie die Wiedergabe
im Studio prüfen. Danach einen authentifizierten Modell-Turn über MCP testen.
Ein solcher Turn lief im bisherigen MCP-Nachweis noch nicht.

Die Werkzeuge für Bildaustausch, Revision, Render und Wiedergabe stehen in
`scripts/studio/control.py`. Aktuellen Stand mit `git log -4 --oneline`
prüfen, die Kontingente nach 300 und 10.080 Minuten abgleichen und lokal
checkpointen. Keine Zugangsdaten aus dem Vault übernehmen.

## Eigene Offline-Shots · 06.12.2026

Die Crew kann einen abgeschlossenen Shotplan in **Offline illustrations**
oder **Offline motion preview** umsetzen. Pillow erzeugt pro Shot eine
reproduzierbare stilisierte Komposition. FFmpeg animiert sie optional als
stumme Kamerafahrt. Studio importiert die Medien einzeln und setzt sie
mit der geplanten Dauer in die Timeline. Die Textkarten bleiben auswählbar.

Der Browserlauf renderte beide Modi mit zwei unterschiedlichen Szenen zum
7-Sekunden-MP4. Die Kamerabewegung wurde anhand unterschiedlicher Frame-
Hashes bestätigt. Der Textentwurf war dabei eine Fixture. Die Bild- und
Videopipeline lief lokal und ohne Provider-Anfragen.
[Browsernachweis](crew-offline-visuals-2026-12-06.json) ·
[Studio-Ansicht](crew-offline-visuals-2026-12-06.png)

**Nächster Schritt.** Die animierten Clips mit einem automatisch erzeugten
Sprecher- oder Ambient-Track kombinieren. Für fotorealistische Shots eine
separat bestätigte, kostenlose Bildroute ergänzen. Pollinations lieferte
anonym nur einen reproduzierbaren Cache-Treffer, frische Anfragen scheiterten.
Cloudflare Workers Free ist ein Kandidat mit Tageslimit und eingerichtetem
Konto. [Pollinations-Status](https://github.com/pollinations/pollinations/issues/11603) ·
[Cloudflare-Kontingent](https://developers.cloudflare.com/workers-ai/platform/pricing/)

## Bildmaterial im Storyboard austauschen · 06.12.2026

**Replace picture** im Clip-Inspector importiert oder wählt Bildmaterial
aus der Mediathek. Der Austausch behält Schnittposition, Dauer, Clip-ID und
Übergänge. Im Browser wurde AURA ONE importiert, eingesetzt, per Undo und
Redo gewechselt und als Teil einer 7-Sekunden-Sequenz gerendert. Ein
separater HTTP-Aufruf setzte den Quell-In-Point über `studio.replace_visual`.
[Nachweis](crew-replace-visual-2026-12-06.json)

**Nächster Arbeitsauftrag für Claude oder Freebuff.** Einen bestätigten
Bild- oder Videogenerator mit 0-EUR-Route pro Shot anbinden. Generierte
Dateien durch den Media-Import führen und über `studio.replace_visual`
platzieren. Den Export mit einem neuen Briefing und mindestens zwei
unterschiedlichen erzeugten Medien prüfen. In einem separaten Schritt den
lokalen Werkzeugvertrag aus einem authentifizierten Codex-Turn aufrufen.
[Werkzeugvertrag](STUDIO_CONTROL.md)

314 Tests bestanden, 7 abgewählt. Quotenstand beim Checkpoint 42 % im
300-Minuten-Fenster und 57 % im Wochenfenster.

## Steuerung aus einem lokalen Agenten-Client · 06.12.2026

Der Studio-Control-Vertrag enthält Start, Status und Stopp für den Draft,
Storyboard-Platzierung und revisionstreuen Render. Live Cinema übernimmt
externe Änderungen über die bestehenden Projektereignisse. Ein separater
HTTP-Client ließ fünf Rollen über NVIDIA NIM, Pollinations und Kilo arbeiten
und renderte daraus „Paper light“ als 12-Sekunden-MP4. Ein Fixture-Lauf
prüfte parallele Rollen, Timeline und Programmmonitor ohne Browser-Reload.
[Vertrag](STUDIO_CONTROL.md) · [Live-Nachweis](crew-control-live-2026-12-06.json) ·
[Fixture-Nachweis](crew-control-ui-2026-12-06.json) ·
[Oberfläche](crew-control-active-2026-12-06.png)

**Übergabe für Claude oder Freebuff.** Die Steuerwerkzeuge sind im
`GET /api/studio/control/tools` beschrieben. Den dort belegten Ablauf von
Crew bis MP4 beibehalten, als Nächstes austauschbare Medien für die Shotkarten
und authentifizierte Werkzeugaufrufe aus dem Codex-App-Server testen.
Projektbezogene Belege und 0-EUR-Routing beibehalten.

Die Projektsuite meldete 313 bestanden und 7 abgewählt.

## Crew, Storyboard und REA-Vergleich · 06.12.2026

**Live Cinema → Crew** startet eine parallele Vorproduktion, zeigt jeden
Rollenstatus und öffnet gespeicherte Teilergebnisse. Drei Vorlagen unterstützen
den Brief. **Build storyboard** legt die Shotkarten aus dem fertigen Draft
als bearbeitbare Clips in einer leeren Sequenz ab. Der reguläre Render erzeugt
ein MP4, das in **REA** direkt als Vergleich auswählbar ist.

Der Browserlauf „Greenhouse after dark“ lief mit fünf Rollen über NVIDIA NIM,
Pollinations und Kilo. Das Ergebnis wurde als 15-Sekunden-H.264-MP4 gerendert
und neben AURA ONE abgespielt. Ein separater Fixture-Lauf prüfte Vorlagen,
Stoppen, Teilergebnis, Timeline, Reload und den unterstützten Flow-Handoff.
OpenRouter antwortete über `openrouter/free` mit PONG und meldete Kosten 0.
OVHcloud Anonymous antwortete beim direkten Kurztest mit PONG. Spätere
Studio-Aufrufe stießen dort auf 429.
[Live-Nachweis](crew-live-2026-12-06.json) ·
[Fixture-Nachweis](crew-fixture-2026-12-06.json) ·
[OpenRouter](openrouter-free-2026-12-06.json) ·
[REA-Vergleich](crew-rea-comparison-2026-12-06.png)

**Weiter für Claude oder Freebuff.** Mit `git log -3 --oneline` den Checkout
prüfen. Als Nächstes die gestarteten Crew-Aktionen durch den Studio-Control-
Vertrag abbilden und aus einem Chat-Client auslösen. Danach pro Shot ein
originales Bild oder Video über eine bestätigte 0-EUR-Route anbinden und die
Textkarten im vorhandenen Ablauf austauschen. Zum Nachweis ein neues
Briefing, eine reale Timeline und einen gemessenen MP4-Export verwenden.
Windows-Release und Google-Flow-Generation sind weiterhin getrennte Arbeiten.

Die Projektsuite meldete 312 bestanden und 7 abgewählt. Ruff und die
JavaScript-Syntaxprüfungen liefen ohne Fehler.

## Upstream-Referenzanalyse · 06.12.2026

**REA** startet aus dem Studio heraus den gepinnten lokalen
[rea-video](https://github.com/JuneYaooo/rea-video)-Prozess für importierte
Videos. Der Browserlauf mit AURA ONE erfasste zwei Einstellungen bei
0 und 8,583 Sekunden, prüfte die Wiedergabe neben einem zweiten Video,
den Bericht, den ZIP-Download mit anschließendem `videomd.check`,
die Persistenz und die Übernahme eines Änderungswunsches in den Draft-Inspector.
Der Lauf nutzte einen isolierten Datenordner und lokale MP4-Dateien.
[Browsernachweis](rea-browser-2026-12-06.json) ·
[Screenshot](rea-browser-2026-12-06.png) ·
[Setup und Bedienung](../release/REA_GUIDE.md)

**Nächster Schritt.** Aus einem echten Studio-Entwurf mit REA-Schnittprofil
eine neue Sequenz erzeugen, diese lokal rendern und im Vergleichsplayer
öffnen. Danach die Upstream-Analyse im gepackten Windows-Build nachweisen.

Die Projektsuite meldete 311 bestanden und 7 abgewählt. Ruff und
`node --check` waren sauber. Die offizielle Quotenabfrage meldete während
des Checkpoints 75 % im 300-Minuten-Fenster und 62 % im Wochenfenster.

## Live-8080-Verifikation · 05.12.2026

Der laufende Studio-Prozess auf **127.0.0.1:8080** (PID 32188) wurde nach einer Vorprüfung
(keine aktiven Drafts, zwei Projekte, nur abgeschlossene Renders) kontrolliert
neu gestartet. Er bedient jetzt den aktuellen Quellstand; AURA auf 64474 blieb
unangetastet. Die Rollenmatrix antwortet dort mit **HTTP 200**, 12 Rollen,
11 Providern und **121.303** Katalogzuordnungen. Das Casting-Panel lud im
Browser 11 Provider-Karten, 91 Rollen-Chips und 100 Assignment-Zeilen
(davon 25 Writer-Zeilen).

Der **„Open Flow (assisted)“**-Button funktionierte im laufenden App-Fenster:
Der Handoff antwortete HTTP 200, der Prompt mit dem Brief landete im Clipboard,
das Popup navigierte nach `https://flow.google.com/`; Console und Page
blieben fehlerfrei. Es bleibt ein manueller Assisted-Handoff, keine
Account-Automatisierung.

Der UI-Harness lief gegen denselben 8080-Server bei **1280×720, 1366×768 und
1920×1080**. Alle drei Viewports bestanden ohne Console-/Page-Fehler:
Drag, Trim, Split, Undo/Redo, Reload-Persistenz und echter MP4-Drop; bei
1280×720 zusätzlich Render, Download und Fullscreen.
[Nachweis](ui-qa-2026-12-05-8080/ui_check.json)

**Echter paralleler Production-Draft:** Fünf Rollen wurden über die laufende
API ausgeführt; Writer/Kamera/QA über NVIDIA NIM, Researcher/Sound über
Pollinations. Beide Paare überlappen zeitlich, alle fünf Ergebnisse sind
persistiert, `role_applied=true`, `role_fallback=false`, jeweils
`cost_status=free` und kein gemeldeter Preis. [Erfolgsnachweis](live-parallel-draft-2026-12-05.json)
· [erster fehlgeschlagener Versuch](live-parallel-draft-failed-2026-12-05.json).
Der erste Versuch brach nach zwei Ergebnissen ab; die Diagnose zeigte einen
unvollständigen Kamera-Rollenaufruf. Die Runtime verwirft jetzt leere oder im
Token-Limit abgeschnittene Antworten und versucht das nächste validierte freie
Ziel. Zwei anschließende getrackte Läufe bestanden alle fünf Rollen; der
Reproduktionsbefehl ist `scripts/qa/live_crew_draft.py`.

**Aktueller Stand:** vollständige Suite **310 passed, 7 deselected**, Ruff clean,
`node --check` clean. Feature-Commit `f9c0abe`; dieser Doku-Checkpoint folgt
direkt darauf. Kein Push.

## Rollen-Ausführung und UI-QA · 05.12.2026

Die Studio-Oberfläche wurde mit dem getrackten Harness in einem isolierten
Server (`127.0.0.1:8137`, `.tmp/qa_data_final`) bei **1280×720, 1366×768 und
1920×1080** frisch geprüft. Alle drei Viewports bestanden: kein horizontaler
Overflow, Drag (Startframe verschoben und persistiert), Trim (Dauer verkürzt
und persistiert), Split (4→5 Clips), Undo/Redo, Reload-Persistenz und ein
echter MP4-Drop. Bei 1280×720 zusätzlich Render, Download, Fullscreen-Ein-
und -Austritt, Simple- und Live-Workspace. Keine Console- oder Page-Errors.
Die Fixture-Auswahl ignoriert jetzt `QA_Drop_*` aus vorherigen Viewports;
jeder Viewport startet mit denselben drei Fixture-Clips.
[Ergebnis](ui-qa-2026-12-05.json) · [Visueller Bericht](UI_QA_2026-12-05.md)

Build-/Temp-Reste im Repository wurden entfernt, darunter `.tmp/cinema-director-qa`
(ca. 1,1 GB), QA-Fixtures, Pytest-Basetemp, `__pycache__`, `.ruff_cache` und
temporäre Provider-Hilfsdateien. `dist/`, `artifacts/`, `data/` und `.venv`
blieben erhalten. Freier Speicher: **18 GB → 19 GB**. Die Bereinigung war
jedoch nicht vollständig sicher: Fünf AURA-QA-Assets und der ursprüngliche
Render wurden ebenfalls gelöscht. Die Assets wurden aus dem überlebenden Final
neu geschnitten und der Render als `renders/render_3654545b83.mp4` neu erzeugt;
das ist **kein byte-identischer Original-Render**. Alle fünf Asset-URLs und der
Render liefern wieder HTTP 200 auf `127.0.0.1:64474`. Das offene AURA-Fenster
hält noch ein kleines Profil/DB (~17 MB).

Verifikation: vollständige Suite nach den Audit-Fixes **310 passed,
7 deselected**; fokussierte Provider-/Studio-Suite **197 passed**; Ruff clean; `node --check` für Studio- und Draft-JS clean.
Keine bestätigten UI-Fehler, daher kein Layout-Eingriff. Die Prompt-Galerie
wurde auf die deklarierten Template-Parameter abgeglichen.

**Live-Rollenroute:** Elf Provider tragen jetzt 121.303 Katalogzuordnungen
(Rollen-Schema 3). Sechs Draft-Rollen wurden mit dem echten ProviderRuntime
geprüft; alle sechs antworteten über NVIDIA NIM mit PONG, `role_applied=true`
und `role_fallback=false`. [Nachweis](role-routing-live-2026-12-05.json)

**Live-Parallelität:** Zwei echte freie Provider (NVIDIA NIM und Pollinations) antworteten gleichzeitig mit PONG in 3,81 s. Das belegt Netzwerk-/Provider-Parallelität, nicht einen vollständigen Draft über zwei Provider. [Nachweis](live-parallel-providers-2026-12-05.json)

**Google Flow, Assisted:** Der Draft-Button „Open Flow (assisted)“ bereitet den
Prompt lokal vor, kopiert ihn und öffnet Flow in einem neuen Tab. Anmeldung und
Generierung bleiben manuell; es gibt keine vorgetäuschte API-Automatisierung.
Der Button wurde im Live-8080-Browserlauf bei 1280×720 angeklickt; Endpoint, Clipboard und Popup-Navigation funktionierten.

**NVIDIA-Nachtest am 05.12.2026:** Neuer DPAPI-Schlüssel gespeichert. Katalog HTTP 200. Ultra, Lightning und Bolt antworteten jeweils HTTP 200 mit PONG. Die Antworten enthielten keine Kostenangabe. Das offizielle Fünf-Stunden-Kontingent meldete anschließend 0 %, das Wochenkontingent 84 %. [Nachweis](nvidia-nemotron-retest-2026-12-05.json)

## Übergabe an Freebuff · Provider und One-Prompt-Produktion

Der aktuelle Feature-Commit ist `f9c0abe`; der Live-8080-Doku-Checkpoint folgt direkt darauf. Der ältere Rollen-/UI-QA-Block bezog sich auf `2b12621` / `9bd412c`.
Die Timeline speichert Undo und Redo mit Revisionsprüfung. Die
Playwright-Suite bestand bei 1280 × 720, 1366 × 768 und 1920 × 1080.
Browser-Emulation mit DPR 1,25 und 1,5 wurde zusätzlich geprüft.
[Visuelle Nachweise](VISUAL_QA.md)

- **OmniRoute:** Authentifizierter Import von 16.971 sichtbaren
  Katalogeinträgen aus dem laufenden Laptop-Gateway. Der Studio-Adapter
  benutzt die Alias-Ansicht und einen begrenzten Wiederholungsversuch
  bei HTTP 503. Text-, Bild-, Audio- und Video-Einträge sind katalogisiert.
  Für 0 EUR ist ein verifizierbarer Schutz der tatsächlich gewählten
  Upstream-Verbindung erforderlich, bevor Studio Inferenz darüber anbietet.
  [Nachweis](omniroute-live-2026-12-05.json)
- **NVIDIA:** Der rotierte DPAPI-Schlüssel liest den Katalog. Ultra,
  Lightning und Bolt lieferten bei echten Textanfragen HTTP 200 mit PONG;
  die Antworten enthielten keine Kostenangabe. Das lokale 40-RPM-Gate bleibt.
  [Nachweis](nvidia-nemotron-retest-2026-12-05.json)
- **Erledigt:** Der Draft-Worker startet Script und Recherche optional
  parallel, führt danach Shotplan und Sound zusammen und lässt QA prüfen.
  Jeder Task bekommt jetzt seine Studio-Rolle an den Runtime-Router; die
  Runtime löst sie über die Katalogmatrix in höchstens vier kostenlose
  Provider/Modell-Ziele auf und fällt sonst auf die normale freie Route
  zurück. Provider, Modell, Rolle, Start, Ende und Ergebnis werden pro Task
  persistiert. Der Server-Default bleibt sequenziell; die UI-Checkbox ist
  optional. Der Live-Lauf mit NVIDIA NIM und Pollinations ist oben zweifach belegt und bestanden; der getrackte Reproduktionsbefehl ist `scripts/qa/live_crew_draft.py`.
- **Danach:** Einen kurzen Klärungsschritt mit Stil- und Formatvorschlägen,
  Template-Auswahl und visuellen Referenzvorschauen vor die Produktion
  setzen. Verifizierte Medienjobs aus dem Shotplan an die echte Timeline
  hängen. Bild-, Audio- und Videofähigkeiten pro Route prüfen, bevor das
  Studio sie als verfügbar meldet.
- **Google und Referenzen:** Google Flow erfordert ein verifiziertes
  Mindestalter von 18 Jahren. Charakterreferenzen, Medienimport und
  REA-Analysen sind unabhängige Entwicklungswege.
  [Google Flow Help](https://support.google.com/flow/answer/16353333?hl=en)

Letzter für die Übergabe erfasster Stand des offiziellen
Kontingents: 11 % für fünf Stunden, 86 % für die Woche.
Reset-Zeitpunkte stehen in `CURRENT_STATE.json`.
Freier Speicher auf C: rund 19 GB. Der Build-Stand 2.8.0
und bestehende Medienartefakte blieben erhalten. Der aktuelle Studio-Server auf 8080 läuft weiter. Das separat geöffnete AURA-Fenster bleibt zur Ansicht verfügbar; seine QA-Medien sind nach der versehentlichen Löschung nur teilweise rekonstruiert.

## Cinema Director · Studio-Arbeitsbereiche · 05.12.2026

Ausgangscommit `acbd672` auf `master`. Der Workspace-Schalter verbindet
Simple, Professional und Live Cinema mit derselben SQLite-Sequenz. Simple
führt durch den lokalen Medienworkflow. Live Cinema liest gespeicherte
Projektaktionen und Renderereignisse und kann die Sequenz manuell
synchronisieren. Professional behält Timeline und Inspector. Die
Moduspräferenz verwendet ein lokales Cookie, damit sie auch zwischen
Launcher-Starts mit wechselnden Ports verfügbar bleibt.

**Codex App Server:** In `AI Accounts` prüft das Studio den lokalen
Codex App Server in einem temporären Profil. Die Windows-Runtime
hat den Handshake, den Kontostatus, das Start-Ereignis einer
schreibgeschützten Lesesitzung und deren Beenden nachgewiesen.
[Verbindungstest](cinema-director-codex-session.png)

**ChatGPT-Anmeldung:** Der offizielle lokale OAuth-Flow ist im
Provider Hub angebunden. Registrierung, verifizierte Identität,
Plan-Freigabe, Reconnect, verschlüsselte Speicherung, Erneuerung,
Modellliste und Abmeldung wurden als Vertragstests mit simulierten
OpenAI-Antworten ausgeführt. Die echte Browser-Oberfläche und die
Sperre bei fehlender Kontoautorisierung sind geprüft. Eine echte
ChatGPT-Freigabe und Konto-Inferenz stehen aus.
[Kontoseite](cinema-director-chatgpt.png)

**Produktionslauf:** Der Draft-Inspector hat Script, Shotplan und
redaktionelle Prüfung in drei echten anonymen Kilo-Free-Aufrufen erzeugt
und im Projekt gespeichert. Die AURA-Schnittfassung wurde aus vier
animierten Ausschnitten mit lokalem Stereo-Score in der Studio-Timeline
zusammengesetzt, nach Tonmessung korrigiert und vollständig abgespielt.
[Produktion und Reproduktion](AURA_ONE.md)

**Studio-Control:** Die Loopback-Registry liefert Projektzustand,
Events und Ausführungsbelege. Live Cinema nutzt den selben
Server-Sent-Event-Stream. Die Cursor-Fortsetzung wurde an einem
laufenden Studio geprüft. [Protokoll](STUDIO_CONTROL.md)

**Nächster konkreter Schritt:** einen ChatGPT-Plan-Token nach
Nutzerfreigabe an einen isolierten Codex-Kindprozess übergeben und eine
kurze autorisierte Textsitzung ausführen. Die vorhandenen projektgebundenen
Lesewerkzeuge als erlaubte dynamische Codex-Tools einbinden.
[App Server](https://learn.chatgpt.com/docs/app-server)
· [Sign in with ChatGPT](https://developers.openai.com/siwc/quickstart)
· [App Server mit ChatGPT-Plan](https://developers.openai.com/siwc/token-sharing-open-source/codex-app-server)

**Quotenprotokoll:** Die offizielle Codex-Host-Abfrage meldete während des
Arbeitsblocks zuletzt 48 % für 300 Minuten und 92 % für 10.080 Minuten.
Reset-Zeitpunkte stehen in `CURRENT_STATE.json`. Vor dem nächsten
Arbeitsblock neu abfragen. Die kleinste relevante Reserve bestimmt den
Arbeitsmodus. Bei höchstens 8 % verbleibender Nutzung nur noch sichern
und übergeben. Ohne verlässliche Abfrage lautet der Status `UNKNOWN`.

**Tests:** In der Sandbox `TMP` und `TEMP` auf das vorhandene
Repository-Verzeichnis `.tmp` setzen und den Basistestordner dort
anlegen. `pytest tests -q --basetemp=.tmp/cinema-director-pytest`
prüft die Studio-Suite. Die ungezielte Test-Collection erfasst zusätzlich
einen Capsule-Cinema-Upstream-Test, der `cv2` benötigt.

**Offene Gates:** vollständiger Simple-Produktionsassistent, reale
ChatGPT-Freigabe, Codex-Produktion, paralleler Multi-Provider-Betrieb,
generative Bewegtbilder,
Human Takeover, native visuelle Windows-/DPI-Prüfung und Windows-Release.
Google Flow setzt ein verifiziertes Mindestalter von 18 Jahren voraus.
Der lokale Medienimport bleibt verfügbar.
[Google Flow Help](https://support.google.com/flow/answer/16353333?hl=en)

## Historischer Release-Checkpoint · 2.8.0 „Signal“

Stand: 05.12.2026. Finaler lokaler Stand; `dist/` ist nicht getrackt und
wird aus dem jeweiligen Commit neu gebaut. Maßgebliche Artefaktwerte stehen
in `dist/BUILD_MANIFEST.json`.

## Verifizierter Zustand

- Kanonischer Einstieg: `desktop_launcher.py`; `Start-Studio.ps1` ist ein
  dünner Wrapper. Kein zweiter Server-Startpfad.
- **193 Tests** grün (`pytest tests --ignore=tests/test_capture_github.py`),
  **41** fokussierte Studio-/Timeline-/Build-/Capsule-Tests grün, Ruff grün;
  im Clean-Archiv 188 passed/5 skipped.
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

1. **Separates Windows-Benutzerkonto** und interaktive Setup-Dialoge prüfen;
   der isolierte Pfad-Zyklus und der direkte Silent-Lauf sind belegt.
2. **Capsule-Provider-Lauf** mit autorisiertem Budget und vorhandenen
   Providern; die lokale Paketgenerierung ist belegt.
3. **Timeline v2**: Wipe/Speed-Ramp/Keyframes, Farbkorrektur, Audio-Ducking,
   Undo/Redo; erst mit echten Pixeltests.
4. **Frontend-Struktur**: `app.js`/CSS in Panels und ein getyptes API-Modell
   aufteilen; Multi-Viewport-Regression (1280/1366/1920).
5. **Echte Produktionsmedien** optional paketieren und den
   `available`-Pfad mit gelieferten MP4s testen; aktuell 0 verfügbar.
6. **Upstream-Capsule-Befunde** an das Upstream-Projekt melden, nicht lokal
   stillschweigend ändern.

## Arbeitsbaum

`dist/` ist absichtlich nicht getrackt. Submodule sind lokal initialisiert;
ein frischer Checkout braucht
`git submodule update --init rea-video capsule-cinema` für die
Upstream-Tests.
