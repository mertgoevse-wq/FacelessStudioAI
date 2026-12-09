# Live-Crew-Werbespot · 09.12.2026

Dieser Lauf ersetzt die Fixture-Preview vom 08.12.2026. Die Crew lief echt,
parallel und ohne Fixture-Flags. Der Film entstand lokal als Code-Film in
`standard`, die Stimme mit Piper, das Klangbett mit dem neuen
`felt-paper`-Profil. Google Flow war nicht beteiligt; es gibt keine
Flow-Generierung in diesem Lauf.

## Lauf

| Feld | Wert |
|---|---|
| Projekt | `proj_dba6a5802f45` |
| Draft | `a36f2caa8d9c4914bf9955122c9cd361` |
| Crew-Modus | live, parallel, keine Fixture-Flags |
| Engine | `code` |
| Look | `felt-storybook` |
| Qualität | `standard` (640×360, 20 spp, 12 Render-fps) |
| Seed | 2026 |
| Narrator | `piper:de_DE-thorsten-medium`, Rate 150 |
| Klangbett | `felt-paper`, Gain −14 dB |
| Render | `render_323e72f4cb` |

## Rollen und Provider

Alle fünf Rollen liefen über freie Routen; es gab keine bezahlten Aufrufe und
keine Fixture-Flags. Die Latenzen sind die gemessenen Provider-Antwortzeiten.

| Rolle | Provider | Modell | Latenz | Kosten |
|---|---|---|---:|---|
| Writer | `nvidia_nim` | `nvidia/nemotron-3.5-lightning-30b-a3b` | 12.318 ms | `free` |
| Researcher | `pollinations` | `openai-fast` | 6.332 ms | `free` |
| Cinematographer | `nvidia_nim` | `nvidia/nemotron-3.5-lightning-30b-a3b` | 10.630 ms | `free` |
| Sound | `kilo` | `kilo-auto/free` | 26.342 ms | `free` |
| QA | `nvidia_nim` | `nvidia/nemotron-3.5-lightning-30b-a3b` | 19.600 ms | `free` |

Summe: NVIDIA NIM 3, Pollinations 1, Kilo 1. Rohbeleg:
`docs/mission/live-crew-advert-2026-12-09.json`.

## Ablauf

1. Die Live-Crew erzeugte das 4-Shot-Storyboard (Hook, Space, Touch, Echo)
   mit 240 Frames und 1 s Quell-Tail pro Shot.
2. Der Code-Film rendierte die 240 Frames in 16:30 min
   (ca. 10–12 s/Frame) in `standard`.
3. Piper synthetisierte die Narration, masterte sie auf Broadcast-Pegel und
   platzierte sie; das Bild wurde proportional von 240 auf 236 Frames
   gestaucht.
4. Das `felt-paper`-Bett wurde als 10-s-WAV importiert, auf 236 Frames
   getrimmt und mit −14 dB unter die Stimme gelegt.
5. Der FFmpeg-Schnitt brauchte 3,32 s und erzeugte 9,833 s H.264/AAC.

## Ergebnis

| Messwert | Wert |
|---|---|
| Datei | `artifacts/productions/faceless-studio-advert.mp4` |
| Dauer / Auflösung | 9,833 s, 1280×720, 24 fps |
| Codecs | H.264 / AAC |
| Bytes / Bitrate | 2.035.484 / 1.656 kbps |
| SHA256 | `fa053eca2866e3645062dbf97c4fc574b4c4ffebcef86f73ac0ef4088153c23e` |
| Loudness | −16,0 LUFS, −3,03 dBTP |
| QC | 5/5: lesbar, Audio, keine schwarzen oder eingefrorenen Strecken, keine Copy-Findings |

Die Narration:

> Eine kleine Idee. Ein stiller Ort. Papier und Licht. Eine Geschichte, die
> man behält. Fäisläss Studio macht daraus einen Film.

„Fäisläss“ ist eine phonetische TTS-Hilfe. Die geschriebene Marke bleibt
„Faceless Studio“. Die Einzelzeile wurde von Whisper als „Faceless Studio“
erkannt; im Mix hörte das Basismodell „Faiselstudio“ und „Fällen“. Das ist
ein Grenzfall der ASR, kein bewiesener Hörfehler.

## Vergleich mit der ersetzten Preview

| | Preview 08.12. | Standard 09.12. |
|---|---|---|
| Dauer | 10,25 s | 9,833 s |
| Interne Platte | 480×270, 8 spp | 640×360, 20 spp |
| Pixel | 129.600 | 230.400 (1,78×) |
| Samples/Frame | 8 | 20 (2,5×) |
| Bitrate | 1.594 kbps | 1.656 kbps |
| Laplacian-Varianz | 46,6 | 70,13 (+50,5 %) |
| Crew | Fixture | live, 5/5 Rollen |

Die Laplacian-Zahl ist ein grober Schärfeindikator, kein SSIM: Die Live-Crew
lieferte einen anderen Shotplan. Die neue Quelle hat aber objektiv mehr Pixel
und Samples, und die Kanten sind messbar schärfer. Deshalb wurde die Preview
ersetzt.

## Ehrliche Grenzen

- **Kein menschlicher Seh-/Hörtest.** Der Agent sah vier Frames
  (`faceless-studio-advert-contact-2026-12-09.png`) und transkribierte die
  Tonspur mit Whisper. Ein Mensch muss den Film noch ansehen und anhören.
- **Die Filz-Szene ist keine Fotorealistik.** Der Shotplan nennt Papier,
  Schreibtisch und Hand; der Code-Film-Renderer interpretiert das als
  gemeinsame Filz-Landschaft mit Papierfliegern. Das ist der bewusste Look,
  nicht Higgsfield-Qualität.
- **`final` ist auf dieser Maschine nicht vertretbar.** 960×540/48 spp
  brauchte auf der Live-Szene ca. 75 s/Frame; nach zwei Frames wurde
  gestoppt. 236 Frames wären fast 5 h. `standard` ist der höchste Modus, der
  für einen 10-s-Spot praktikabel ist.
- **Google Flow ist nicht in diesem Lauf.** Der Mini-Browser ist gebaut und
  headless getestet, aber das Profil ist abgemeldet. Es wurde keine neue
  Generierung gestartet und kein Credit ausgegeben.
- **Chatterbox ist nicht installiert.** 3,2 GB Gewichte plus isolierte
  Python-3.12-Runtime gegen 4,0 GB frei. Die Werbestimme ist Piper.
- **Wan2.1/LTX sind nicht installiert.** Keine CUDA-GPU, 4,0 GB frei; die
  ComfyUI-Graphen sind schema-geprüft, aber ohne Gewichte.

## Reproduktion

```bash
# Storyboard (standard)
curl -s -X POST http://127.0.0.1:8143/api/studio/projects/proj_dba6a5802f45/production-draft/a36f2caa8d9c4914bf9955122c9cd361/storyboard \
  -H 'Content-Type: application/json' -H 'Origin: http://127.0.0.1:8143' \
  -d '{"revision":1,"style":"code","film_look":"felt-storybook","film_quality":"standard"}'

# Narration, Bett und Render: .tmp/renarrate.py
# QC und Transkript: .tmp/qc_advert.py
```

## Belege

- `artifacts/productions/faceless-studio-advert.evidence.json`
- `artifacts/productions/faceless-studio-advert.mp4.qc.json`
- `docs/mission/faceless-studio-advert-contact-2026-12-09.png`
- `docs/mission/live-crew-advert-2026-12-09.json`
- `docs/mission/HIGGSFIELD_STACK.md`
- `docs/mission/FILM_STACK_ROADMAP.md`
