# Higgsfield-Stack im Studio · 09.12.2026

Der Kern des Studios hat drei lokale Video-Pfade. Alle drei lesen dieselben
fünf Looks und denselben MCSLA-Prompt-Compiler. Dazu kommt Google Flow als
gehosteter, angemeldeter Pfad für fotorealistische Clips. Kein lokaler Pfad
braucht einen bezahlten Schlüssel, ein Cloud-Konto oder einen Modell-Download.

| Pfad | Was rendert | Voraussetzung | Status |
|---|---|---|---|
| **Code film** | Jede Frame als WebGPU-Path-Tracing aus Geometrie, Licht und Papier-/Filz-Material | Node 22.12+, Chrome/Edge, `npm ci` im vendored Engine-Ordner | live verifiziert |
| **LTX-Video** | Text-zu-Video über die eingebauten ComfyUI-Nodes | lokaler ComfyUI-Server + LTX-Checkpoint | Graph-Schema geprüft, kein `/prompt`-Lauf, kein Modell installiert |
| **Wan2.1** | Text-zu-Video über `WanImageToVideo` | lokaler ComfyUI-Server + Wan-UNET, umt5-Encoder, VAE | Graph-Schema geprüft, kein `/prompt`-Lauf, kein Modell installiert |

## Was eingebaut wurde

### Herkunft und Lizenzen

`vendor/PINNED.json` pinnt jede Quelle. Die Lizenztexte liegen in
`vendor/*/LICENSE`; die zusätzlichen Notices stehen in
`docs/release/THIRD_PARTY_LICENSES.txt`.

- **higgsfield-video-engineer** (MIT, `082bfd7…`): Path-Tracer, Skill-Notizen
  und Engine. Der Renderer selbst ist unverändert.
- **higgsfield-ai/skills** (MIT, `27000402…`): Faceless-Video- und
  Prompt-Engineering-Referenzen. Keine CLI, kein Konto.
- **MCSLA** stammt aus **OSideMedia/higgsfield-ai-prompt-skill** (MIT,
  `e90ed07…`), nicht aus `higgsfield-ai/skills`. Die Formel ist in
  `vendor/mcsla/MCSLA.md` zusammengefasst und in
  `scripts/studio/film_style.py` implementiert.
- **unslop-anything** (MIT, `43cf15e…`): `detect.js`, `tells.md`,
  `styles.md`, `treatment.md`. Wird als deterministisches Regelwerk benutzt,
  nicht als fertiges Theme.
- **Open-Higgsfield**: nur als Architektur-Referenz gelesen. Es ist ein
  kostenpflichtiger Plattform-Client (`id:secret`, gehostete Generierungs-API)
  und im gepinnten Baum liegt keine Lizenzdatei. Deshalb wurde kein Code
  kopiert und keine Bezahlroute eingebaut; das Katalog- und Ein-Prompt-Muster
  ist bereits eigenständig im Studio umgesetzt. Ohne Lizenz ist eine
  Code-Übernahme rechtlich nicht vertretbar.
- **Wan2.1 / LTX-Video**: Quelltext und Gewichte sind nicht gebündelt. Die
  Modelle laufen ausschließlich über ComfyUI; ihre Checkpoint-Lizenzen sind
  vor einer Weitergabe zu prüfen.

### Gemeinsame Sprache

`scripts/studio/film_style.py`:

- fünf Looks: `paper-diorama`, `editorial-collage`, `felt-storybook`,
  `noir-stage`, `product-studio`
- `compile_prompt()` erzeugt `Model / Camera / Subject / Look / Action`, rotiert
  Shot-Größen und Linsen und entfernt Labels, Timecodes und Markup. Der
  Code-Film-Pfad kompiliert denselben Prompt; der Renderer nutzt den
  kompilierten Text für seine Set-Erkennung, das Asset-Label behält die
  rohe Shot-Zeile.
- `shot_prompts()` hält den Look über eine ganze Produktion stabil
- `SLOP_PHRASES` wird vom Prompt-Compiler und vom Output-QC geteilt

`scripts/studio/film_qc.py` prüft das fertige MP4: Lesbarkeit, Dauer,
schwarze und eingefrorene Strecken, Loudness, fehlendes Audio bei
gewünschter Narration und generierte Marketing-Sprache im Shotplan. Ein
fehlgeschlagener Scan wird als `warn` mit „quality is unknown“ gemeldet,
nie als bestandener Scan. Der Bericht liegt als `<render>.mp4.qc.json`
neben dem Film. Unslop prüft hier Text und die Studio-Oberfläche, nicht die
Bildästhetik mit einem visuellen Modell.

### Code film

- `code_film_scene.mjs` baut deterministische Paper-/Felt-Sets für
  `coast`, `city`, `forest`, `product` und `abstract`, inklusive Kamera,
  Tiefenschärfe, Nebel und Lichtern.
- `code_film_render.mjs` rendert die Frames über den vendored Path-Tracer
  und beendet Chrome mit einem begrenzten `pt.close()`.
- `code_film.py` prüft Node/Chrome/npm, baut die Spec, ruft den Renderer,
  kodiert mit FFmpeg und platziert die Clips über `place_storyboard`.
- Qualitätsstufen: `preview` (480 px, 8 spp, 10 fps), `standard`
  (640 px, 20 spp, 12 fps), `final` (960 px, 48 spp, 15 fps).

### LTX und Wan

`comfy_video.py` baut ausschließlich Graphen aus eingebauten Nodes:

- LTX: `CheckpointLoaderSimple`, `EmptyLTXVLatentVideo`,
  `LTXVConditioning`, `KSampler`, `VAEDecode`, `CreateVideo`, `SaveVideo`
- Wan: `UNETLoader`, `CLIPLoader`, `VAELoader`, `WanImageToVideo`,
  `KSampler`, `VAEDecode`, `CreateVideo`, `SaveVideo`

`/api/studio/film/engines` meldet getrennt, ob Nodes fehlen oder Modelle
fehlen. Der Generate-Pfad verweigert den Auftrag vor dem Queueing, wenn der
Graph nicht erfüllt werden kann. Ergebnisse werden über den normalen
Medienimport übernommen; es gibt keinen zweiten Timeline-Pfad. Die Graphen
wurden gegen die von ComfyUI 0.47.0 gemeldeten Node-Schemata gebaut; ohne
installiertes Modell wurde **kein** `/prompt`-Request abgeschickt. Der
Status ist deshalb „schema-geprüft“, nicht „live generiert“.

### Produktionslauf und UI

`ProductionRequest` kennt jetzt `code`, `ltx` und `wan` sowie `film_look`
und `film_quality`. `ProductionRuns` wählt den passenden Pfad, legt das
Storyboard, wartet auf den Render und schreibt den QC-Bericht. Die Antwort
enthält `qc`; Engine, Look, Qualität und Seed werden mit dem Lauf
persistiert; die Run-API liefert sie nach einem Reload, und die Crew-Ansicht
liest sie statt nur der aktuellen Select-Werte. Ein vollständiger
UI-Produktionslauf mit Reload ist noch nicht durchgespielt. Der separate
**Build storyboard**-Pfad kann dieselben Engines jetzt ebenfalls wählen;
seine Look-Liste kommt aus demselben Serverkatalog, und nicht verfügbare
Engines sind dort mit dem konkreten Modellhinweis deaktiviert. Ein Code-Film
läuft pro Projekt nur einmal; nach Storyboard und Narration bekommt der
Render ein frisches 30-Minuten-Fenster statt am alten Crew-Deadline zu
scheitern.

Die Studio-Oberfläche wurde nach den unslop-Regeln nachgezogen:

- Platzhalter hat ein `aria-label`
- Meta-Zeilen ohne Mittelpunkt-Ketten
- keine tracked-caps-Eyebrows mehr
- Status-Punkte sind schmale Balken
- Upload-Fortschritt respektiert `prefers-reduced-motion`

`node vendor/unslop-anything/detect.js web/studio --platform web --json`
meldet nach den Änderungen **1** statt **13** Befunden. Der verbleibende
`decorative-pulse` ist die echte Upload-Fortschrittsanimation; sie ist keine
dekorative Deko und hat jetzt einen Reduced-Motion-Fallback.

## Werbevideo mit Live-Crew (09.12.2026)

Dieser Lauf ersetzt die Preview vom 08.12.2026. Die Crew lief echt, ohne
Fixture-Flags: Writer, Researcher, Cinematographer, Sound und QA über
NVIDIA NIM, Pollinations und Kilo, alle `cost_status=free`.

| Messwert | Wert |
|---|---|
| Datei | `artifacts/productions/faceless-studio-advert.mp4` |
| Dauer / Auflösung | 9,833 s, 1280×720, 24 fps, H.264/AAC |
| Bytes / SHA256 | 2.035.484 / `fa053eca2866e3645062dbf97c4fc574b4c4ffebcef86f73ac0ef4088153c23e` |
| Engine / Look / Qualität / Seed | Code film / Felt storybook / `standard` / 2026 |
| Interne Platte | 640×360, 20 spp, 12 Render-fps |
| Stimme | `piper:de_DE-thorsten-medium`, 236 Frames, final −16,0 LUFS, −3,03 dBTP |
| Klangbett | `felt-paper`, −14 dB, `scripts/studio/sound_bed.py` |
| Bild | 240 → 236 Frames proportional an die Stimme angepasst |
| QC | 5/5 pass: lesbar, Audio, keine schwarzen oder eingefrorenen Strecken, keine Copy-Findings |
| Renderzeit | 3,32 s für den FFmpeg-Schnitt; der Code-Film-Render brauchte 16:30 min für 240 Frames |
| Belege | `faceless-studio-advert.evidence.json`, `faceless-studio-advert.mp4.qc.json`, `faceless-studio-advert-contact-2026-12-09.png` |

Die alte Preview (10,25 s, 480×270/8 spp, SHA256 `92ca955c…`) wurde ersetzt.
Die neue Quelle hat 1,78× so viele Pixel und 2,5× so viele Samples pro Pixel.
Die Laplacian-Varianz stieg von 46,6 auf 70,13 (+50,5 %). Das ist kein
SSIM-Vergleich, weil die Live-Crew einen anderen Shotplan liefert.

**Tests.** Der volle Lauf meldet **448 passed, 7 deselected** in 136,27 s
(eine Cache-Permission-Warnung, keine Fehler). Neu enthalten sind fünf
Flow-Browser-, drei Sound-Bed- und die Multilingual-Chatterbox-Tests.

**Ehrliche Grenzen.** Die Code-Film-Szene bleibt eine Filz-Landschaft; der
Shotplan (Papier, Schreibtisch, Hand) wird als gemeinsames Filz-Set
interpretiert, nicht wörtlich. Es gab keinen menschlichen Seh- oder Hörtest:
nur vier Frames und ein Whisper-Transkript. Whisper base hört im Mix
„Faiselstudio“ und „Fällen“; die Einzelzeile wurde als „Faceless Studio“
erkannt. Die Schreibweise „Fäisläss“ ist nur eine TTS-Hilfe, die Marke bleibt
„Faceless Studio“. `final` (960×540, 48 spp) brauchte auf der Live-Szene ca.
75 s pro Frame und wurde nach zwei Frames gestoppt; für 10 s Film wären es
fast 4 h. `standard` ist der höchste vertretbare Modus auf dieser Maschine.

### Laufzeit und Qualitätsstufen

| Stufe | Intern | spp | fps | Gemessen | Entscheidung |
|---|---|---|---|---|---|
| `preview` | 480×270 | 8 | 10 | ca. 0,7 s/Frame (108 s/40) | zu weich |
| `standard` | 640×360 | 20 | 12 | ca. 10–12 s/Frame; 240 Frames in 16:30 min | gewählt |
| `final` | 960×540 | 48 | 15 | ca. 75 s/Frame; 10 s Film ≈ 3,8 h | verworfen |

## Google-Flow-Mini-Browser (09.12.2026)

**Update 09.12.2026:** Das Profil ist angemeldet. Zwei echte Flow-Clips wurden
generiert, geladen und montiert: `showcase-flow-cup-2026-12-09.mp4` (9:16) und
`showcase-flow-noir-2026-12-09.mp4` (16:9), beide 8 s, 720p nativ, Omni 1.2
Flash, 24 angezeigte Credits pro Clip, kein Kauf. Details:
`FLOW_SHOWCASE_2026-12-09.md`. Der Live-Test darunter beschreibt den Stand vor
der Anmeldung; die Grenze ist aktualisiert.

`scripts/studio/flow_browser.py` startet einen persistenten
Playwright-Chromium (headless per Default) und stellt ihn über loopback-only
REST bereit: `/api/studio/google-flow/browser/{start,screenshot,click,type,key,goto,scroll,import,close,stop,status}`.
Der Download ist ein Klick im Flow-UI; es gibt keine eigene `/download`-Route.
Die Crew-Ansicht zeigt den Screenshot als kleinen Browser, leitet Mausklicks
und Tasten an die Seite weiter und importiert einen Flow-Download über den
normalen Medienimport.

Live getestet: `https://flow.google.com/` geladen, Screenshot 1280×800,
Mausklick (640, 600) führte zu `https://flow.google.com/about`, Stop → OFFLINE,
0 Page-Errors. Der Import-Test nahm
`docs/mission/flow-lantern-studio-2026-12-07.mp4` auf: Asset
`asset_c79497f66394`, 3,0 s, 720×1280, SHA256 `1429e51f…`. Belege:
`docs/mission/flow-browser-2026-12-09.json`,
`flow-browser-headless-2026-12-09.png`, `flow-browser-panel-2026-12-09.png`.

**Grenze.** Das Profil ist angemeldet. Zwei echte Flow-Clips wurden geladen
(24 Credits pro Clip, 48 angezeigt, kein Kauf). Die Sitzung ist lokal und
kann jederzeit eine neue Passkey-/Telefonprüfung verlangen. Flow hat keine
dokumentierte Agenten-API; der Browser ist Bedienung, kein API-Ersatz.
1080p/4K sind Upscales und wurden nicht gekauft.

## Live-Beleg (Code film)

Lauf über `scripts/qa/code_film_check.py`, preview, 640×360, 12 fps,
Paper diorama:

| Messwert | Wert |
|---|---|
| Render | `docs/mission/code-film-live-2026-12-08.mp4` |
| Dauer / Auflösung | 4,0 s, 640×360, 12 fps, H.264 |
| Bytes / SHA256 | 233.749 / `0d2a8017b79838cce8a299eb77ba7d297b10a97ae2a04f60d8a78dbde663c175` |
| Wandzeit | 108,2 s für 40 Frames bei 480×270, 8 spp |
| QC | `ok: true`; lesbar, keine schwarzen oder eingefrorenen Strecken, keine Copy-Findings |
| Standbild | `docs/mission/code-film-live-2026-12-08.png` |
| Maschinenbeleg | `docs/mission/code-film-live-2026-12-08.json` |

Der Lauf bestätigt Node 24.22, Chrome, installierte Engine-Abhängigkeiten und
den vendored Renderer. Die erste Frame kompiliert Shader (ca. 2 s), danach
lagen die Frames bei etwa 0,4–1,8 s. Die vollständige Projektsuite meldet
**439 passed, 7 deselected**; darunter Film-Stack-, Fixture-, Browser- und optionale-Engine-Tests.

## ComfyUI-Status auf dieser Maschine

Am 08.12.2026 auf `http://127.0.0.1:8199` gemessen:

- ComfyUI **0.47.0**, 16,8 GB RAM, 4,4 GB frei
- Nodes vorhanden: `EmptyLTXVLatentVideo`, `LTXVConditioning`,
  `WanImageToVideo`, `CreateVideo`, `SaveVideo`, `UNETLoader`,
  `CLIPLoader`, `VAELoader`
- Checkpoints: nur `v1-5-pruned-emaonly-fp16.safetensors`
- UNET-Liste und CLIP-Liste: leer
- VAE-Liste: nur `pixel_space`

Damit sind LTX und Wan **nicht** generierbar. Die UI nennt genau diesen
Grund, statt einen Fehlschlag vorzutäuschen. Für einen echten Lauf müssten
ein LTX-Checkpoint bzw. Wan-UNET, umt5-Encoder und Wan-VAE in die
ComfyUI-Modellordner gelegt werden. Auf dieser Maschine fehlen dafür der
Speicherplatz und eine dedizierte GPU; die Modelle werden nicht automatisch
geladen.

## Automatische Engine- und Stimmenwahl (08.12.2026)

- **Eine Look-Datei.** `scripts/studio/film_looks.json` ist die einzige
  Quelle für Label, Palette, Kamera, Licht und `scene`-Werte. Python
  (`film_style.py`) und der Node-Renderer (`code_film_scene.mjs`) lesen sie;
  `LookKey` ist bewusst `str`, damit ein neuer Look nur in der JSON ergänzt
  wird. Die API validiert unbekannte Looks mit einem 422 statt still auf
  Paper diorama zurückzufallen.
- **Auto-Engine.** Die Crew-Ansicht sendet standardmäßig `auto`.
  `ProductionRuns` wählt der Reihe nach einen verfügbaren lokalen
  Wan2GP-MCP-Endpunkt, Code film, einen verfügbaren LTX-/Wan-Graphen und sonst
  illustrierte Motion; die gewählte Engine steht danach als Provenance im
  Lauf. Der API-Default bleibt `motion`, damit bestehende Aufrufer nicht
  ungefragt einen teuren Render starten.
- **Chatterbox.** `chatterbox_voice.py` spricht nur ein lokales, per
  `FACELESS_CHATTERBOX_DIR` benanntes Modell an. Es lädt nie automatisch
  Gewichte. Unterstützt werden English und Multilingual (`t3_mtl23ls_v2`,
  `s3gen.pt`, `ve.pt`, Grapheme-Datei); `detect_language()` wählt `de` oder
  `en`. Die Ausgabe wird wie Piper auf Broadcast-Pegel gemastert. Die
  Installation ist hardwareblockiert: 3,2 GB Gewichte plus isolierte
  Python-3.12-Runtime gegen 4,0 GB frei. `scripts/setup/install-chatterbox.ps1`
  und `chatterbox_worker.py` sind vorbereitet und geparst, aber nicht
  installiert. `requirements-chatterbox.txt` nennt Torch und die
  Python-3.11/3.12-Einschränkung.
- **OpenWhispr.** `/api/studio/dictation/status` und
  `/api/studio/dictation/transcribe` und `-upload` sind lokal-origin-geschützt. Der
  Transkriptionspfad nutzt `faster-whisper` mit einem vom Nutzer
  bereitgestellten Modell (`FACELESS_WHISPER_MODEL`) und findet lokale
  `models/whisper-*` automatisch. Installiert ist `models/whisper-base`
  (Systran faster-whisper-base, 142 MB, mehrsprachig, gitignored). Die
  deutsche Transkription des Werbespots lief lokal. Die Crew-Ansicht hat
  einen lokalen Diktat-Knopf, der Audio aufnimmt, über
  `/api/studio/dictation/transcribe-upload` transkribiert und den Brief füllt;
  die Cloud-API wird nur als Status gemeldet, nie automatisch aufgerufen.
- **Open Generative AI.** Der lokale Wan2GP-MCP-Endpunkt
  (`FACELESS_OPEN_GENERATIVE_MCP`, Default `127.0.0.1:7866/mcp`) spricht den
  MCP-v1-Handshake (`initialize`, `notifications/initialized`, `tools/list`),
  prüft `wangp_get_model_availability` für `t2v_1.3B`, startet
  `wangp_generate`, pollt `wangp_get_job` und lädt den Clip über
  `wangp_create_gallery_download`. Ein eigener Storyboard-Zweig importiert die
  Clips, und `auto` wählt den Endpunkt vor LTX/Wan. MuAPI und andere bezahlte
  Cloud-Routen sind bewusst nicht verdrahtet; ohne lokalen Wan2GP-Server
  meldet der Status den konkreten Blocker. Der Fake-MCP-Test prüft den
  kompletten Handshake inklusive Download.
- **Deterministischer Lauf.** `FACELESS_FIXTURE_CREW=1` ersetzt die
  Provider-Crew durch fünf feste Rollen; `FACELESS_STUB_CODE_FILM=1` ersetzt
  den Renderer durch farbige FFmpeg-Clips; `FACELESS_FIXTURE_FAIL=1` erzwingt
  den Fehlerpfad. Der HTTP-Test prüft Provenance, Reload und Fehlerstatus
  ohne echte Provider; ein Playwright-Test bedient zusätzlich die echte
  Crew-Ansicht, startet die Produktion und prüft die Provenance nach einem
  Browser-Reload.

## Checkpoint-Prüfung (08.12.2026)

| Kandidat | Lizenz | Download/Größe | Hardware | Entscheidung |
|---|---|---|---|---|
| Wan2.1 T2V 1.3B | Apache-2.0 | Diffusion 2,84 GB + umt5-Encoder + VAE | 8,19 GB VRAM laut Upstream; CUDA/ROCm | **nicht installiert** |
| LTX-Video 2B 0.9.x | OpenRAIL-M bzw. LTXV Open Weights (Umsatzschwelle) | Checkpoint plus T5, deutlich über 10 GB | hohe VRAM-/RAM-Last, kein CUDA hier | **nicht installiert** |

Gemessen: C: 476 GB, **1,9 GB frei**; Intel Iris Xe (kein CUDA), rund 2 GB
Adapter-RAM, Python 3.14. Der Wan-Diffusions-Checkpoint allein ist größer als
der freie Speicher; LTX braucht zusätzlich einen großen Textencoder. Eine
Installation wäre weder vollständig noch lauffähig. Nötige Schritte für einen
späteren Rechner: ≥20 GB freien Speicher, NVIDIA-GPU mit ≥8 GB VRAM,
CUDA-PyTorch, ComfyUI-Modelle für Wan (UNET/umt5/VAE) oder LTX (Checkpoint/T5),
dann `FACELESS_COMFY_URL` setzen und `/api/studio/film/engines` prüfen. Keine
Gewichte werden automatisch geladen.

## Grenzen

- Der Code-Film ist ein bewusst stilisierter Paper-/Felt-/Noir-Look, kein
  fotorealistisches Higgsfield-Ergebnis. Mit 0 EUR und dieser Hardware ist
  ein Modell in Higgsfield-Qualität nicht erreichbar.
- LTX/Wan sind vorbereitet und getestet, aber ohne lokale Gewichte nicht
  live generiert. Die Graphen sind gegen die installierten Node-Schemata
  gebaut; ein echter Modelllauf steht aus.
- Es gab keinen menschlichen Seh- oder Hörtest. Belegt sind FFprobe-Werte,
  QC-Regeln, vier Frames und ein Whisper-Transkript. Der Live-Werbespot hat
  noch keinen Menschen gesehen oder gehört.
- Google Flow ist angemeldet; zwei 8-s-Clips wurden generiert, geladen und
  montiert (48 angezeigte Credits, kein Kauf). Die Sitzung ist lokal; 1080p/4K
  sind Upscales und wurden nicht gekauft.
- Chatterbox Multilingual ist nicht installiert; die Werbestimme ist Piper.
  Wan2.1/LTX haben keine lokalen Gewichte und diese Maschine hat kein CUDA.
- Die UI wurde bei 1280×720 geladen und die Engine-/Look-Auswahl
  programmatisch geprüft; kein vollständiger Klickpfad durch eine
  Produktion mit echtem Crew-Modell.

## Reproduktion

```powershell
# Tests
$env:TMP = ".tmp"; $env:TEMP = ".tmp"
.\.venv\Scripts\python.exe -m pytest tests -q --basetemp=.tmp/pytest-full

# Code-Film live
.\.venv\Scripts\python.exe scripts/qa/code_film_check.py --root .tmp/code-film-live

# Engine-Status
Invoke-RestMethod http://127.0.0.1:8142/api/studio/film/engines

# Unslop
node vendor/unslop-anything/detect.js web/studio --platform web --json
```

Für ComfyUI muss `FACELESS_COMFY_URL` auf den laufenden Server zeigen, z. B.
`http://127.0.0.1:8199`.
