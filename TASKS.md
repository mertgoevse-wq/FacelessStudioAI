# TASKS.md — Faceless Studio AI

## Release-Checkpoint 04.12.2026 (`c2cc9ef`)

- Frischer Checkout, neue CPython-3.14.7-venv: **172 passed, 5 skipped**.
- Volle Suite mit Upstream-Inhalten auf den Pins: **177 passed**, Ruff grün.
- Portable/ZIP/Setup: SHA256 3× OK; Portable-Smoke mit Render `done`.
- Kanonischer Einstieg: `desktop_launcher.py`; `Start-Studio.ps1` ist Wrapper.
- Upstream: gepinnte Submodule + Adapter; Capsule-Validator bleibt PARTIAL.
- Details: `docs/mission/CLEAN_BUILD_REPORT.md`, `TEST_EVIDENCE.md`.

## ✅ ABGESCHLOSSEN (Milestone 1)
1. **Projekt-Setup & Dependencies**:
   - `package.json` für Remotion 4.x & Workspace initialisiert.
   - Python venv mit allen Abhängigkeiten (fastapi, uvicorn, pyttsx3, playwright, faster-whisper, pydantic, requests).
2. **GitHub Research Agent** (`scripts/github_research.py`):
   - Ermittlung aktueller AI-Repos via GitHub API mit verifizierten Fallback-Daten.
   - Output: `output/repos.json` mit 5 Repos (langchain, llama_index, stable-diffusion-webui, ollama, ComfyUI).
3. **TTS & Audio Engine** (`scripts/tts_engine.py`):
   - Offline-TTS mit pyttsx3 (Charon-Stimme, Amerikanisches Englisch).
   - Output: `output/voiceover.mp3` (2.2 MB).
4. **Manifest Generator** (`scripts/create_manifest.py`):
   - Erstellt reproduzierbares Projekt-Manifest `output/manifest.json`.
5. **Pipeline Orchestrierung** (`scripts/pipeline.py`):
   - End-to-End Automatisierung: Research → TTS → Manifest → Render-Trigger.
6. **Remotion Composition** (`src/Root.tsx`):
   - 60s vertikales Video (1080x1920 @ 30 FPS) mit Intro (0-6s), 5 Repo-Sektionen (6-54s), Outro (54-60s).
   - Remotion 4.x kompatibel (manuelle `sequence()` Implementierung, `staticFile()` für Assets).
   - Animationen: fadeIn/Out, slideUp/Down, scaleIn, typingEffect, progress bars.
7. **Web Control Center** (`scripts/server.py`):
   - FastAPI Server auf Port 8080 mit Web-UI (Prompt-Feld, Generate-Button, Progress, Preview).
   - API Endpoints: GET /api/health, POST /api/generate, GET /api/status.
8. **PowerShell Start-Skript** (`Start-Studio.ps1`):
   - One-Click Start für Backend + Web-UI + optional Remotion Studio.
9. **Test-Render & Validierung**:
   - `output/video.mp4` erfolgreich gerendert (1800 Frames).
   - FFprobe validiert: 1080×1920, 30fps, 60.00s Dauer.
10. **Faster Whisper Transkription** (`scripts/transcribe.py`): ✅ ERLEDIGT
    - Wortgenaue Transkription für kinetische Untertitel.
    - Output: `output/captions.json` mit Wort-Level Timestamps.
11. **Playwright Capture Agent** (`scripts/capture_github.py`): ✅ ERLEDIGT
    - Automatisierte Screenshots/Aufnahmen von GitHub Repo-Seiten.
    - Integration in Remotion Composition als B-Roll.
12. **Playwright Capture Assets in Remotion integriert** ✅ ERLEDIGT
    - Hero Images als Background mit Blur/Opacity in Repo-Sektionen
    - Terminal Recordings (WebM/PNG Fallback) als Picture-in-Picture
    - Code-Snippet Carousel mit Fade-In/Out Animationen
    - Automatische Erkennung von WebM vs PNG Format
    - Interpolate Fix für Remotion 4.x (monoton steigende inputRange)
    - Final Render validiert: `output/video.mp4` (3.4 MB, 1080×1920, 30fps, 60.00s)

---

## 🚀 AUTONOMOUS LIVE CINEMA MISSION (Waves 1-7)

### Wave 1 — Visible Foundation & Desktop Shell
| # | Task | Beschreibung | Status | Priorität |
|---|------|--------------|--------|-----------|
| W1.1 | Production Event System | `scripts/events/bus.py` — Persistent event bus with SQLite storage | ✅ ERLEDIGT | **P0** |
| W1.2 | Desktop Shell | `desktop_launcher.py` — kanonischer Edge-App-Start; `scripts/desktop_shell.py` entfernt | ✅ ERLEDIGT | **P0** |
| W1.3 | Unified Studio Shell | `web/studio/` — Workspace mit Navigation, Preview, Timeline & Agenten-Events | ✅ ERLEDIGT | **P0** |
| W1.4 | Mission Specification | `docs/AUTONOMOUS_LIVE_CINEMA_MISSION.md` saved & linked | ✅ ERLEDIGT | **P0** |

### Wave 2 — Reference Intelligence
| # | Task | Beschreibung | Status | Priorität |
|---|------|--------------|--------|-----------|
| W2.1 | REA-Video Worker Integration | Integrate REA-Video analyzer as standalone production worker | ✅ ERLEDIGT | **P0** |
| W2.2 | VIDEO.md Normalization | Normalizing VIDEO.md reports into versioned ReferenceAnalysis artifacts | ✅ ERLEDIGT | **P1** |
| W2.3 | Style DNA Compiler | Reference analysis to Style DNA artifacts (`scripts/integrations/style_compiler.py`) | ✅ ERLEDIGT | **P0** |
| W2.4 | Animated Template Previews | Live animated previews for style families | 🔴 TODO | **P1** |

### M2A: Foundation & Quality (Woche 1-2)
| # | Task | Beschreibung | Status | Priorität |
|---|------|--------------|--------|-----------|
| 1.1 | Spec speichern | `docs/MILESTONE_2_HYBRID_CINEMA_STUDIO.md` bereits erstellt | ✅ | — |
| 1.2 | Roadmap & Tasks ableiten | TASKS.md mit detailliertem Breakdown aktualisieren | ✅ | — |
| 1.3 | Repository Audit | Linting (ESLint, Ruff), Type-Check (tsc, mypy), Tests (vitest, pytest), CI Config | ✅ ERLEDIGT | **P0** |
| 1.4 | Baseline Quality verifizieren | FFprobe, CLIP-Score, VMAF, Loudness (EBU R128) für `output/video.mp4` | ✅ | **P0** |
| 1.5 | Quality Gates implementieren | `scripts/quality/gates.py` — CLIP, VMAF, Loudness, True Peak, Sync, Captions, Technical, Policy | ✅ | **P0** |
| 1.6 | Test-Suite aufbauen | Unit Tests (getrennte Ordner: `tests/unit/`, `tests/integration/`), Coverage ≥ 80% | 🟡 Teilweise | **P0** |
| 1.7 | SQLite Schema + Migration | `scripts/memory/schema.sql`, `scripts/memory/manager.py` mit sqlite-vec | ✅ | **P0** |

### M2B: Provider Hub (Woche 2-3)
| # | Task | Beschreibung | Status | Priorität |
|---|------|--------------|--------|-----------|
| 2.1 | Provider Registry Architecture | `scripts/providers/base.py`, `store.py`, `credentials.py`, `service.py`, `api.py` — Typen, SQLite-Persistenz, Capability-Status (`supported`/`unsupported`/`unverified`), Presets | 🟢 Teilweise | **P0** |
| 2.2 | NVIDIA NIM Provider finalisieren | `scripts/providers/nvidia_adapter.py` — OpenAI-kompatibler Direct Adapter: Model Discovery, Health, Chat, Streaming, JSON-Output, Tool Calls, Fehler-/Rate-Limit-/Timeout-Mapping. **Offline getestet; Live-Inferenztest mit echtem Key offen** | 🟢 Teilweise | **P0** |
| 2.3 | Groq Provider | `scripts/providers/groq.py` — Ultra-fast Llama 3.1 Text Generation | 🔴 TODO | **P1** |
| 2.4 | Google Gemini Provider | `scripts/providers/gemini.py` — Text, Vision, Code | 🔴 TODO | **P1** |
| 2.5 | Local Provider: LM Studio | `scripts/providers/lm_studio.py` — GGUF Models via OpenAI-compatible API | 🔴 TODO | **P1** |
| 2.6 | Local Provider: Ollama | `scripts/providers/ollama.py` — Local Models via Ollama API | 🔴 TODO | **P1** |
| 2.7 | Local Provider: llama.cpp | `scripts/providers/llama_cpp.py` — Local Server | 🔴 TODO | **P2** |
| 2.8 | Local Provider: ComfyUI | `scripts/providers/comfyui.py` — Image/Video Gen | 🔴 TODO | **P2** |
| 2.9 | Secure Credential Storage | `scripts/providers/credentials.py` — Windows DPAPI (`CryptProtectData`) benutzergebunden; Ciphertext in SQLite, Key niemals im Klartext | ✅ | **P0** |
| 2.10 | Provider Settings UI | `web/providers/index.html` — Settings → Providers mit 10-Schritte-Connect-Flow, echte API-Calls, kein simulierter Zustand | ✅ | **P0** |
| 2.11 | Semantic Router | `scripts/providers/router.py` — Embedding-basiertes Routing, Rule Engine | 🔴 TODO | **P0** |
| 2.12 | Budget Manager | `scripts/providers/budget.py` — Daily/Monthly/Project Limits, Alerts | 🔴 TODO | **P1** |
| 2.13 | Vertical Slice Test | Vollständig grün (Unit-Tests, Registry, Budget, DPAPI-Credential-Speicherung, Provider Hub UI & Adapter) | ✅ ERLEDIGT | **P0** |

### M2C: REA-Video Integration (Woche 3-4)
| # | Task | Beschreibung | Status | Priorität |
|---|------|--------------|--------|-----------|
| 3.1 | REA-Video Status prüfen | `./rea-video` lokal prüfen (scripts/, integrations/capsule_cinema/, run_remake.py, to_capsule.py) | ✅ | **P0** |
| 3.2 | VIDEO.md Parser & Generator | `scripts/integrations/rea_video_analyzer.py` — Parse/Generate VIDEO.md Format | ✅ | **P1** |
| 3.3 | Style DNA Extractor | CLIP Embeddings, Color Palette, Typography, Motion Signature, Audio DNA | ✅ | **P1** |
| 3.4 | Template Matching | Style DNA → Remotion Template Similarity | ✅ | **P1** |
| 3.5 | Template Preview Component | `src/TemplatePreview.tsx` — Side-by-Side Diff (Reference vs Template) | ✅ | **P2** |
| 3.6 | Capsule Cinema Pipeline | Reference → Analysis → Remake → Capsule → Production; Upstream-Adapter/Validator vorhanden, Windows-Validatorfehler blockiert Generierung | 🟡 PARTIAL | **P2** |

---

## 📋 GEPLANT (Milestone 2 Fortsetzung)

### M2D: Multi-Agent Production Engine (Woche 4-6)
| # | Task | Beschreibung | Status | Priorität |
|---|------|--------------|--------|-----------|
| 4.1 | Agent Framework | BaseAgent, Task, ProductionPlan, Dependencies | ✅ ERLEDIGT | **P0** |
| 4.2 | Planner Agent | Prompt → Task Graph (Research, Writer, Director, Editor, QA, Publisher) | ✅ ERLEDIGT | **P0** |
| 4.3 | Researcher Agent | GitHub, Web, Papers, Docs Recherche | ✅ ERLEDIGT | **P1** |
| 4.4 | Writer Agent | Script, Voiceover, Captions, Metadata | ✅ ERLEDIGT | **P1** |
| 4.5 | Director Agent | Shot List, Scene Graph, Style DNA Application | ✅ ERLEDIGT | **P0** |
| 4.6 | Editor Agent | Remotion Composition Generation | ✅ ERLEDIGT | **P0** |
| 4.7 | QA Agent | Quality Gates Auto-Run, Auto-Fix | ✅ ERLEDIGT | **P1** |
| 4.8 | Publisher Agent | Export, Upload, Metadata, Thumbnails | ✅ ERLEDIGT | **P2** |
| 4.9 | Hardware-Aware Scheduler | GPU Affinität, VRAM Budget, Thermal Throttling | ✅ ERLEDIGT | **P1** |

### M2E: Director Modes & UI (Woche 6-7)
| # | Task | Beschreibung | Status | Priorität |
|---|------|--------------|--------|-----------|
| 5.1 | Mode Enum & Session | Autonomous / Supervised / Collaborative / Manual | ✅ ERLEDIGT | **P1** |
| 5.2 | Supervised Checkpoints UI | Approve/Edit per Stage, Diff View, Auto-Advance | ✅ ERLEDIGT | **P1** |
| 5.3 | Collaborative Mode | Yjs + WebRTC, Real-time Cursors, Comments | ✅ ERLEDIGT | **P2** |
| 5.4 | Manual Mode | AI Assistant Panel, On-Demand Generation | ✅ ERLEDIGT | **P2** |

### M2F: Media Generation (Woche 7-8)
| # | Task | Beschreibung | Priorität |
|---|------|--------------|-----------|
| 6.1 | Media Generator Registry | Unified Interface für TTS, Music, SFX, Video, Image, Avatar, Motion | **P1** |
| 6.2 | TTS Generators | NVIDIA Riva, ElevenLabs, Piper, Coqui, Bark | **P1** |
| 6.3 | Music Generators | Suno, AudioLDM, MusicGen (ComfyUI) | **P2** |
| 6.4 | SFX Generators | ElevenLabs SFX, FoleySynthesis | **P2** |
| 6.5 | Video Generators | NVIDIA Omni, ComfyUI (AnimateDiff, SVD) | **P2** |
| 6.6 | Image Generators | Flux, SDXL, DALL-E 3, Midjourney | **P2** |
| 6.7 | Avatar Generators | SadTalker, Wav2Lip, GeneFace | **P2** |
| 6.8 | Motion Capture | MediaPipe, RTMPose, OpenPose | **P3** |

### M2G: Pixel Art Pipeline (Woche 8)
| # | Task | Beschreibung | Priorität |
|---|------|--------------|-----------|
| 7.1 | Aseprite Parser | `.aseprite` → JSON (Frames, Layers, Palette, Tags) | **P2** |
| 7.2 | Remotion Pixel Art Component | Frame-perfect Timing, Nearest-Neighbor Scaling | **P2** |
| 7.3 | Palette Manager | Classic Palettes (PICO-8, GameBoy, NES, CGA), Extraction, Quantization | **P2** |
| 7.4 | Video Quantization | FFmpeg Pipeline für Palette-Application auf Video | **P3** |

### M2H: Pro Audio/Video Editing (Woche 8-9)
| # | Task | Beschreibung | Priorität |
|---|------|--------------|-----------|
| 8.1 | Timeline Editor | Multi-Track, Razor, Keyframes, Waveforms, Thumbnails | **P2** |
| 8.2 | Audio Processor | EBU R128 (-14 LUFS), Ducking, True Peak Limiting (-1 dBTP) | **P1** |
| 8.3 | Color Grading | LUTs, Color Wheels (Lift/Gamma/Gain), Vignette, Film Grain | **P2** |

### M2I: Quality Gates & Policy (Woche 9)
| # | Task | Beschreibung | Priorität |
|---|------|--------------|-----------|
| 9.1 | Quality Gate Engine | CLIP ≥ 0.85, VMAF ≥ 95, Loudness -14±0.5, Sync ≤ 40ms | **P0** |
| 9.2 | Auto-Fix Pipeline | FFmpeg Commands für häufige Issues (Loudness, Peak, Sync) | **P1** |
| 9.3 | Policy Guardrails | NSFW, PII, Copyright Detection | **P2** |

### M2J: Memory & Knowledge Graph (Woche 9-10)
| # | Task | Beschreibung | Priorität |
|---|------|--------------|-----------|
| 10.1 | SQLite + sqlite-vec Setup | Entities, Relations, Vector Index | **P1** |
| 10.2 | Entity Extraction | Repos, Technologies, Concepts, Persons | **P1** |
| 10.3 | Relation Building | GraphRAG: uses, depends_on, similar_to, part_of | **P2** |
| 10.4 | Semantic Search | Context Injection für Agents | **P2** |

### M2K: Windows Installer & Auto-Update (Woche 10-11)
| # | Task | Beschreibung | Priorität |
|---|------|--------------|-----------|
| 11.1 | Tauri 2 Setup | Rust Backend, WebView2, Sidecar (Python + Node) | **P1** |
| 11.2 | MSIX Packaging | Code Signing (EV Cert), Startup Task, File Association | **P1** |
| 11.3 | Auto-Update | GitHub Releases + Tauri Updater, Delta Updates | **P1** |
| 11.4 | Installer Polish | Uninstaller, Shortcuts, Registry, Firewall | **P2** |

---

## 🎯 SOFORTIGE NÄCHSTE SCHRITTE (Nächste 4 Stunden)

1. **M2A.3** — Repository Audit: `pnpm lint`, `pnpm typecheck`, `python -m ruff check`, `python -m mypy`, Tests laufen lassen
2. **M2A.4** — Baseline Quality: `ffprobe output/video.mp4`, CLIP Score, VMAF, Loudness messen
3. **M2A.5** — Quality Gates: `scripts/quality/gates.py` erstellen mit allen Gate-Definitionen
4. **M2B.1** — ✅ Provider-Hub-Grundlagen (`base.py`, `store.py`, `service.py`, `api.py`, `entry.py`)
5. **M2B.2** — 🟡 NVIDIA Direct Adapter offline fertig; **Live-Test mit echtem Key offen** (Cost Tracking noch offen)
6. **M2B.9** — ✅ Credential Manager: Windows DPAPI, Ciphertext in SQLite
7. **M2B.10** — ✅ Provider Settings UI: `web/providers/index.html` (10-Schritte-Flow)
8. **M2C.1** — REA-Video Check: `./rea-video` Status prüfen, Integration testen
9. **Vertical Slice** — 🟡 Offline-Teil grün (51 Tests); offen: Live-Key, lokales Modell, 2 Agent-Tasks

---

## 📝 NOTIZEN & BLOCKER

- **Remotion 4.x Fixes beachten**: Kein `sequence()`, `staticFile()` Pflicht, `interpolate` inputRange monoton steigend
- **Windows Pfade**: Leerzeichen in "Win11 Pro" — immer Anführungszeichen oder Escape nutzen
- **Python venv**: `.venv\Scripts\activate` vor Python Commands
- **NVIDIA API Key**: In `.env` als `NVIDIA_API_KEY` und `NIM_ENDPOINT`
- **REA-Video**: Bereits lokal in `./rea-video` vorhanden — Submodule oder Copy
- **TDD Workflow**: Immer erst Tests schreiben, dann Code (Vitest für TS, pytest für Python)

---

**Letzte Aktualisierung:** 2026-12-04 (Release-Checkpoint `c2cc9ef`)

**Nächster Review:** Nach Capsule-/Setup-/Timeline-Block