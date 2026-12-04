# HANDOFF.md — Faceless Studio AI

## Release-Checkpoint 04.12.2026 (`c2cc9ef`)

- Kanonischer Einstieg: `desktop_launcher.py`; `Start-Studio.ps1` ist ein
  dünner Wrapper; `Start-Studio.bat` und `scripts/desktop_shell.py` wurden
  entfernt.
- **177 Tests** mit Upstream-Inhalten auf den Pins grün; frisches Archiv ohne diese Inhalte:
  **172 passed, 5 skipped**; Ruff grün.
- Clean-Build aus neuer CPython-3.14.7-venv; Portable/ZIP/Setup SHA256 3× OK;
  Portable-Smoke mit echtem Render und Port-Cleanup.
- `rea-video`/`capsule-cinema` sind gepinnte Submodule; `videomd==1.2.0`
  validiert native Exporte. Capsule-Validator bleibt auf Windows PARTIAL.
- Champion v1 (`verified`) wird von der Runtime geladen; echte
  Groq-Requests und Nara→Groq-Fallback sind belegt.
- Die älteren Aussagen in diesem Dokument sind historisch; maßgeblich sind
  `docs/mission/REQUIREMENTS_MATRIX.md` und
  `docs/handoff/PRODUCT_REALITY_MATRIX.md`.

## Stand der Implementierung (Milestone 1 ABGESCHLOSSEN ✅)

### 1. Master-Spezifikation & Dokumentation
- `MASTER_SPEC.md` — Vollständige technische Spezifikation.
- `CLAUDE.md` — Projekt-Regeln & Toolchain (Vibecoding-Workflow, TDD, Conventional Commits).
- `ROADMAP.md` — 3-Milestone Plan (Core Pipeline → AI Enhancements → Desktop App).
- `PROJECT_STATE.md` — Aktueller Status (diese Datei wird live gepflegt).
- `TASKS.md` — Detaillierte Task-Liste mit Status.

### 2. Automatisierte Produktionspipeline (Python)
| Skript | Zweck | Status | Output |
|--------|-------|--------|--------|
| `scripts/github_research.py` | GitHub API Research für Top AI Repos (mit Fallback) | ✅ Fertig | `output/repos.json` |
| `scripts/tts_engine.py` | Offline TTS (pyttsx3, Charon Voice, US English) | ✅ Fertig | `output/voiceover.mp3` |
| `scripts/create_manifest.py` | Reproduzierbares Projekt-Manifest | ✅ Fertig | `output/manifest.json` |
| `scripts/pipeline.py` | Orchestrierung: Research → TTS → Manifest → Render | ✅ Fertig | Trigger für Remotion |
| `desktop_launcher.py` | Kanonischer lokaler Server + Edge-App | ✅ Fertig | Runtime-Einstieg |

### 3. Remotion Video Engine (TypeScript/React)
- **`src/Root.tsx`** — Hauptkomposition `5NewRepos` (1080×1920, 30fps, 1800 Frames = 60s)
  - **Intro (0-6s):** Logo Animation, Titel, Progress Bar
  - **5 Repo-Sektionen (6-54s, je 12s):** Repo Card mit Name, Stars (Count-up), Description, Language Tag, Tech Tags, URL, Progress Bar
  - **Outro (54-60s):** CTA Buttons, Brand Footer, Character Reference (Sascha)
  - **Audio:** `voiceover.mp3` via `<Audio>` + HTMLAudioElement Sync
  - **Kinetic Captions:** `BasicCaptions` Element mit `createTikTokStyleCaptions`, word-by-word Animation, `combineTokensWithinMilliseconds={3000}`, position `bottom: 120, translate: '510px 0px'`
  - **Remotion 4.x Fixes:** Manuelle `sequence()` Helper, `staticFile()` für Assets, `interpolate` Range Fix
- **`src/basic-captions.element.tsx`** — Interactive.create Component mit TikTok-Style Caption Rendering (64px, centered, semi-transparent bg)
- **Assets in `public/`:** `repos.json`, `manifest.json`, `voiceover.mp3`, `captions_remotion.json`, `characters/Sascha/references/master.jpg`

### 4. Web Control Center
- **URL:** `http://localhost:8080`
- **UI:** Prompt-Feld, "Generate Video" Button, Live Progress, Video Preview (`<video>` Tag)
- **API:**
  - `GET /api/health` — Server Status
  - `POST /api/generate` — Triggert Pipeline + Render
  - `GET /api/status` — Job Status Polling

### 5. Start-Skript
- **Kanonischer Einstieg:** `desktop_launcher.py` (startet den lokalen Studio-Server und das Edge-App-Fenster).
- **`Start-Studio.ps1`** ist nur ein dünner Entwicklungs-Wrapper um denselben Einstieg.
- Die früheren Duplikate `Start-Studio.bat` und `scripts/desktop_shell.py` wurden entfernt; es gibt keinen zweiten Server-Startpfad mehr.

### 6. Test-Render ERFOLGREICH ✅
- **Outputs:**
  - `output/video.mp4` (4.3 MB) — Hauptvideo ohne Captions
  - `output/test-captions.mp4` (2.4 MB) — Mit kinetischen Wort-für-Wort Captions
- **FFprobe Validierung (beide):**
  ```
  Width: 1080, Height: 1920, FPS: 30, Duration: 60.000000s
  ```
- **Caption Daten:** `output/captions_remotion.json` — 93 Tokens mit Timestamps & Confidence
- **Render Zeit:** ~2-3 Minuten für 1800 Frames

---

## Nächste Schritte für Milestone 2 (In Entwicklung)

### Priorität 1: Playwright Capture Agent ✅ ABGESCHLOSSEN
- **Ziel:** Echte GitHub Repo Screenshots & Terminal-Aufnahmen als B-Roll
- **Skript:** `scripts/capture_github.py`
- **Features:**
  - Repo Hero Image (README Banner) ✅
  - Code-Snippet Close-ups (main.py, Cargo.toml, go.mod, README.md) ✅
  - Terminal Recording (Installation, Demo Run) via FFmpeg WebM ✅
  - Stars/Forks Counter Animation (Stats JSON) ✅
- **Output:** `public/captures/{repo-name}/*.png|webm|json` ✅
  - `langchain_ai_langchain/`: hero.png, terminal.webm, terminal_frame_*.png, stats.json
  - `ollama_ollama/`: hero.png, snippet_README_md.png, terminal.png, stats.json
- **Tests:** 7 TDD Tests in `tests/test_capture_github.py` — alle grün ✅

### Priorität 2: Playwright Capture Assets in Remotion integriert ✅ ABGESCHLOSSEN
- **Ziel:** Capture Assets als B-Roll in Remotion Composition integrieren
- **Implementierung:** `src/Root.tsx` (Lines 318-452)
- **Features:**
  - Hero Images als Background mit Blur/Opacity in Repo-Sektionen ✅
  - Terminal Recordings (WebM/PNG Fallback) als Picture-in-Picture ✅
  - Code-Snippet Carousel mit Fade-In/Out Animationen ✅
  - Automatische Erkennung von WebM vs PNG Format ✅
  - Interpolate Fix für Remotion 4.x (monoton steigende inputRange) ✅
- **Final Render:** `output/video.mp4` (3.4 MB, 1080×1920, 30fps, 60.00s) — FFprobe validiert ✅
- **Integration:** Remotion `<Video>` / `<Img>` Components in Repo-Sektionen ✅

### Priorität 3: Audio Enhancements

### Priorität 3: Audio Enhancements
- **Hintergrundmusik:** Royalty-free Ambient Track (geduckt -20dB unter Voiceover)
- **Sound Effects:**
  - Whoosh (Sektion-Übergänge, 0.3s)
  - Click/Pop (Tag-Animationen, 0.1s)
  - Keyboard Typing (Code-Sektionen, loop)
  - Success Chime (Stars Count-up Ende)
- **Audio Ducking:** Remotion `<Audio volume={envelope}>` mit Sidechain-Style Envelope
- **Output:** `output/audio_final.mp3` (Voiceover + Music + SFX gemischt via FFmpeg)

### Priorität 4: Character Video Integration (Sascha)
- **Source:** Google Flow generierte Clips (`integrations/google-flow/`)
- **Manifest:** `integrations/google-flow/flow_sample_manifest.json` (v2.0, 5 Szenen)
- **Integration:**
  - Sascha Clips als `<Video>` in Remotion Composition
  - Lip-Sync via Remotion Audio Analysis (falls verfügbar) oder manuelle Timing
  - Static Camera Only (kein Zoom, kein Dolly — per Spec)
  - Szenen: Hook, Intro, Explain, B-Roll Terminal, Outro

### Priorität 5: NVIDIA NIM / OmniRoute Provider Gateway
- **Architektur:** `scripts/providers/` — Unified Interface für alle AI Provider
- **`nvidia_nim.py`:**
  - Text Generation: Llama 3.1 70B/405B (Reasoning, Code, Creative Writing)
  - TTS: Riva / Parakeet (High-Quality, Multi-Speaker)
  - Video Gen: Omni (Image-to-Video, Text-to-Video)
  - Embeddings: NV-Embed-QA
- **Features:** Rate Limiting (Token Bucket), Retry mit Exponential Backoff, Cost Tracking ($/1k tokens), Circuit Breaker
- **Config:** `.env` mit `NVIDIA_API_KEY`, `NIM_ENDPOINT`

### Priorität 6: Dokumentation & Handoff
- `HANDOFF.md` aktuell halten (diese Datei)
- `PROJECT_STATE.md` nach jedem Meilenstein aktualisieren
- `TASKS.md` als Sprint-Backlog pflegen
- Architecture Decision Records (ADR) für wichtige Entscheidungen

---

## Technische Details für Weiterentwicklung

### Wichtige Dateien & Pfade
```
FacelessStudioAI/
├── src/Root.tsx                    # Remotion Composition (Hauptdatei)
├── public/                         # Statische Assets für Remotion
│   ├── repos.json                  # Repo-Daten (5 Einträge)
│   ├── manifest.json               # Video Manifest
│   ├── voiceover.mp3               # TTS Audio
│   └── characters/Sascha/references/master.jpg
├── output/                         # Pipeline Outputs
│   ├── repos.json
│   ├── manifest.json
│   ├── voiceover.mp3
│   ├── video.mp4                   # FINAL RENDER OUTPUT
│   └── (zukünftig: captions.json, captures/, audio_final.mp3)
├── scripts/
│   ├── github_research.py          # GitHub API Research
│   ├── tts_engine.py               # pyttsx3 TTS
│   ├── create_manifest.py          # Manifest Generator
│   ├── pipeline.py                 # Orchestrierung
│   ├── server.py                   # FastAPI Web Server
│   ├── transcribe.py               # TODO: Faster Whisper
│   ├── capture_github.py           # TODO: Playwright Capture
│   └── providers/
│       └── nvidia_nim.py           # TODO: Provider Gateway
├── integrations/
│   └── google-flow/
│       └── flow_sample_manifest.json
├── characters/Sascha/references/master.jpg
├── package.json                    # Remotion 4.x, React 18, TypeScript
├── requirements.txt                # Python Dependencies
├── desktop_launcher.py             # Kanonischer Runtime-Einstieg
├── Start-Studio.ps1                # Dünner Entwicklungs-Wrapper
```

### Umgebungsvariablen (`.env`)
```env
# GitHub
GITHUB_TOKEN=ghp_xxx                 # Für höhere Rate Limits

# NVIDIA NIM (Milestone 2)
NVIDIA_API_KEY=nvapi_xxx
NIM_ENDPOINT=https://integrate.api.nvidia.com/v1

# Remotion
REMOTION_SERVE_URL=http://localhost:3000
```

### Remotion 4.x Besonderheiten (Wichtig für Weiterentwicklung)
1. **Kein `sequence()` mehr** — Manuelle Implementierung in `src/Root.tsx:85-100`
2. **`staticFile()` Pflicht** für Assets in `public/` — Keine relativen Pfade
3. **`interpolate` inputRange muss strikt monoton steigend sein** — Fix: `[120, 180]` statt `[180, 180]`
4. **`useCurrentFrame()` in kleinstem Component** — Performance
5. **CSS `transform` vermeiden** — Stattdessen `translate`, `scale`, `rotate` Props nutzen

### Bekannte Limitationen (Milestone 1)
- Keine echten GitHub Screenshots (nur Platzhalter-Daten)
- Keine Untertitel (Voiceover only)
- Keine Background Music / SFX
- Kein Character Video (nur statisches Referenzbild)
- Kein NVIDIA Provider (nur Offline TTS)
- Keine SQLite DB für History/Caching

---

## Befehle für Entwicklung

```bash
# Dependencies
pnpm install
python -m venv .venv && .venv\Scripts\pip install -r requirements.txt

# Development (kanonischer Einstieg)
.\Start-Studio.ps1          # Wrapper um desktop_launcher.py
# oder direkt:
.venv\Scripts\python.exe desktop_launcher.py

# Pipeline
python scripts/pipeline.py  # Research → TTS → Manifest
python desktop_launcher.py   # Kanonischer Einstieg (oder .\Start-Studio.ps1)

# Render
pnpm build                  # Remotion Render → output/video.mp4

# Validation
ffprobe -v error -select_streams v:0 -show_entries stream=width,height,r_frame_rate,duration -of csv=p=0 output/video.mp4
```

---

## Nächster Entwickler: Quick Start
1. `cd FacelessStudioAI`
2. `.\Start-Studio.ps1` — startet `desktop_launcher.py` und öffnet das Studio-Fenster
3. Im Studio: Provider verbinden, Produktion anlegen, Timeline bearbeiten
4. Export im Studio rendern und die erzeugte Datei prüfen

**Viel Erfolg! 🚀**