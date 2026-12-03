# ROADMAP.md — Faceless Studio AI

## Milestone 1: Core Foundation & First MP4 End-to-End Export (Phases 0-3)
- [x] Master Spec and Project Setup (`MASTER_SPEC.md`, `CLAUDE.md`)
- [ ] Initialize repository structure, package.json / pnpm workspace & Python virtual environment
- [ ] GitHub Research Agent (`scripts/github_research.py`) with real GitHub API / fallback fixtures
- [ ] Provider Gateway (`src/services/provider_gateway.ts` / python equivalent)
- [ ] TTS Engine (Gemini TTS / Piper fallback script)
- [ ] Faster Whisper transcription & alignment script (`scripts/transcribe.py`)
- [ ] Playwright capture script (`scripts/capture_github.py`)
- [ ] Remotion video project setup (`remotion/`) with animated repo cards, captions, and audio
- [ ] First end-to-end 60-second vertical MP4 test render (`5 New GitHub Repositories Every AI Developer Should Know`)
- [ ] FFprobe validation and test suite execution

## Milestone 2: Character Library, Google Flow & Motion Graphics (Phases 4-6)
- [ ] Character Identity System for "Sascha" (`characters/sascha/`)
- [ ] Google Flow Asset Integration / Assisted Flow watcher
- [ ] Advanced Motion Graphics & Audio Ducking
- [ ] Professional Desktop UI (Tauri 2 / React Dashboard)

## Milestone 3: Production Automation, QA & Packaging (Phases 7-9)
- [ ] Multi-Agent Orchestration & Local Job Queue
- [ ] Quality Control report generation
- [ ] Windows Installer & User Guide (`docs/USER_GUIDE.md`)
