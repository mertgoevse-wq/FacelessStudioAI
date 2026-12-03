# TASKS.md — Faceless Studio AI

## Aktive Aufgaben (Sprint 1)
1. **Projekt-Setup & Node/Python Dependencies**:
   - `package.json` für Remotion & Workspace initialisieren.
   - Python venv aufbauen und Abhängigkeiten (requests, playwright, faster-whisper, pydantic) installieren.
2. **GitHub Research Agent**:
   - Skript `scripts/github_research.py` zur Ermittlung aktueller AI-Repos implementieren.
3. **TTS & Audio Engine**:
   - Skript `scripts/tts_engine.py` (Gemini API / Piper fallback) und `scripts/transcribe.py` (Faster Whisper).
4. **Playwright Capture Agent**:
   - Skript `scripts/capture_github.py` für automatisierte Screenshots und Aufnahmen von GitHub Repos.
5. **Remotion Composition**:
   - Remotion-Projekt in `remotion/` mit Videoszene, Repo-Cards, kinetischen Untertiteln und Audiowiedergabe.
6. **End-to-End Test Render**:
   - Automatisches Rendern des 60-sekündigen MP4-Videos im Format 1080x1920 @ 30 FPS und Validierung per FFprobe.
