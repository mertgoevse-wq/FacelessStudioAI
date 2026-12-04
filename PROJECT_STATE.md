# PROJECT_STATE.md — Faceless Studio AI

## Verbindlicher Runtime-Einstieg

`desktop_launcher.py` startet den lokalen Studio-Server und das Edge-App-Fenster.
`Start-Studio.ps1` ist nur ein dünner Wrapper. Die früheren Duplikate
`Start-Studio.bat` und `scripts/desktop_shell.py` wurden entfernt.

## Release-Checkpoint 04.12.2026 (`6c5b445`)

- Clean-Archive-Build aus neuer CPython-3.14.7-venv mit
  `requirements-build.txt`; Portable/ZIP/Setup SHA256 3× OK.
- Portable-Smoke: Health, 21 Effekte, 6 Templates, Champion v1 `verified`,
  Projekt + 2 Clips + Dissolve (12 F), Render `done` (18.583 Bytes), Port zu.
- **177 Tests** mit Upstream-Inhalten auf den Pins grün; Clean-Archiv **172 passed, 5 skipped**;
  Ruff grün. Capture-Suite bleibt opt-in und nicht als bestanden gezählt.
- `rea-video`/`capsule-cinema` gepinnt; VIDEO.md mit `videomd` validiert;
  Capsule-Validator auf Windows reproduzierbar fehlerhaft (PARTIAL).
- Die älteren Statusaussagen weiter unten sind historisch und ersetzen nicht
  die aktuelle `docs/mission/REQUIREMENTS_MATRIX.md`.

## Status: Milestone 1 ABGESCHLOSSEN ✅ | Caption Integration COMPLETE | Milestone 2 Priority 1: Playwright Capture COMPLETE | Milestone 2 Priority 2: B-Roll Integration COMPLETE | M2B Provider Hub: COMPLETE ✅ | M2D Multi-Agent Production Engine: COMPLETE ✅ | M2E Director Modes: COMPLETE ✅
- **Datum:** 2026-12-04
- **Erledigt:**
  - Master-Spezifikation (`MASTER_SPEC.md`) angelegt.
  - Projektkonfiguration (`CLAUDE.md`, `ROADMAP.md`, `TASKS.md`, `PROJECT_STATE.md`) erstellt.
  - Entwicklungsumgebung geprüft (Node v24, Python 3.14, FFmpeg 9.0).
  - **package.json** und **requirements.txt** mit allen Dependencies (Remotion 4.x, FastAPI, pyttsx3, playwright, faster-whisper).
  - **GitHub Research Agent** (`scripts/github_research.py`) mit verifizierten Fallback-Daten implementiert.
  - **TTS Engine** (`scripts/tts_engine.py`) mit pyttsx3 Offline-TTS (Charon-Stimme, Amerikanisches Englisch).
  - **Manifest Generator** (`scripts/create_manifest.py`) für reproduzierbare Projekt-Manifeste.
  - **Pipeline Orchestrierung** (`scripts/pipeline.py`) für End-to-End Automatisierung.
  - **Studio-Server** (`providers.entry` über `desktop_launcher.py`) mit API-Endpunkten; der alte `scripts/server.py`-Pfad ist nicht mehr der Einstieg.
  - **Remotion Composition** (`src/Root.tsx`) für 60s vertikales Video (1080x1920 @ 30 FPS) mit Intro, 5 Repo-Sektionen, Outro.
  - **Kinetic Word-by-Word Captions** — `output/captions_remotion.json` (93 Tokens) in `src/Root.tsx` integriert via `BasicCaptions` Element mit `createTikTokStyleCaptions`, `combineTokensWithinMilliseconds={3000}`.
  - **PowerShell-Wrapper** (`Start-Studio.ps1`) für den kanonischen `desktop_launcher.py`.
  - **Test-Render ERFOLGREICH** — `output/video.mp4` & `output/test-captions.mp4` validiert: 1080×1920, 30fps, 60.00s.
  - **Assets Pipeline** — Alle Assets in `public/` kopiert, `staticFile()` Pattern implementiert.
  - **Playwright Capture Agent** (`scripts/capture_github.py`) — Echte GitHub Repo Screenshots & Terminal-Aufnahmen als B-Roll ✅
    - Hero Images (README Banner) für langchain-ai/langchain & ollama/ollama
    - Code-Snippet Close-ups (README.md für ollama)
    - Terminal Recordings (WebM) via FFmpeg concat aus Code-Block Frames
    - Stats (Stars/Forks/Watchers) als JSON für Counter Animation
    - Output: `public/captures/{repo-name}/*.png|webm|json`
    - 7 TDD Tests alle grün (66s Runtime)
  - **Playwright Capture Assets in Remotion integriert** ✅
    - Hero Images as Background mit Blur/Opacity in Repo-Sektionen
    - Terminal Recordings (WebM/PNG Fallback) als Picture-in-Picture
    - Code-Snippet Carousel mit Fade-In/Out Animationen
    - Automatische Erkennung von WebM vs PNG Format
    - Interpolate Fix für Remotion 4.x (monoton steigende inputRange)
  - **M2B Provider Hub — vertikaler Slice ✅**
    - `scripts/providers/`: `base.py`, `store.py`, `credentials.py` (Windows DPAPI, benutzergebunden), `nvidia_adapter.py`, `service.py`, `api.py`, `entry.py`.
    - `web/providers/index.html`: Settings → Providers mit 10-Schritte-Connect-Flow, ausschließlich echte API-Calls.
    - `.gitignore` schützt `data/` und `*.db`.
  - **M2D Multi-Agent Production Engine & M2E Director Modes ✅**
    - `scripts/agents/framework.py`: Core agent framework (`BaseAgent`, `Task`, `ProductionPlan`, `DependencyManager`).
    - `scripts/agents/planner.py`: Planner Agent breaking prompts into production task graphs.
    - `scripts/agents/director.py`: Director Agent generating shot lists and applying Style DNA.
    - `scripts/agents/editor.py`: Editor Agent generating Remotion compositions and project manifests.
    - `scripts/agents/qa.py`: QA Agent running automated quality gates and verification checks.
    - `scripts/agents/modes.py`: Director Modes (`StudioMode`, `DirectorSession`: Autonomous, Supervised, Collaborative, Manual).
    - Unit Tests für alle Agenten und Modi (`tests/agents/`).
- **In Entwicklung (Milestone 2 Fortsetzung):**
  - Hintergrundmusik, Sound Effects (Whoosh, Klicks, UI FX), Audio Ducking.
  - Character Video Integration (Sascha Clips via Google Flow).
  - Weitere Provider-Adapter (Groq, Gemini, Mistral, OpenRouter, LM Studio, Ollama, llama.cpp, ComfyUI).
  - Tauri 2 Desktop Shell Packaging.
