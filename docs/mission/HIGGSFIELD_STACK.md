# Higgsfield-Stack im Studio · 08.12.2026

Der Kern des Studios hat drei lokale Video-Pfade. Alle drei lesen dieselben
fünf Looks und denselben MCSLA-Prompt-Compiler. Kein Pfad braucht einen
bezahlten Schlüssel, ein Cloud-Konto oder einen Modell-Download.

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
**425 passed, 7 deselected**; 22 davon sind die neuen Film-Stack-Tests.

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

## Grenzen

- Der Code-Film ist ein bewusst stilisierter Paper-/Felt-/Noir-Look, kein
  fotorealistisches Higgsfield-Ergebnis. Mit 0 EUR und dieser Hardware ist
  ein Modell in Higgsfield-Qualität nicht erreichbar.
- LTX/Wan sind vorbereitet und getestet, aber ohne lokale Gewichte nicht
  live generiert. Die Graphen sind gegen die installierten Node-Schemata
  gebaut; ein echter Modelllauf steht aus.
- Es gab keinen menschlichen Seh- oder Hörtest. Belegt sind FFprobe-Werte,
  QC-Regeln und ein Standbild.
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
